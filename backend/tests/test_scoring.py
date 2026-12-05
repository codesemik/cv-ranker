import json
from types import SimpleNamespace

import pytest

from app.services import scoring
from app.services.scoring import ScoringError, compute_total, score_cv, validate_output

CRITERIA = [
    {"name": "Python", "description": "Backend deneyimi", "weight": 5, "required": False},
    {"name": "İngilizce", "description": "", "weight": 1, "required": False},
]


def fake_client(output):
    """Gemini istemcisini taklit eder: `output` dict ise JSON metne çevirip, str ise olduğu gibi döndürür."""
    calls = []

    def create(**kwargs):
        calls.append(kwargs)
        text = output if isinstance(output, str) else json.dumps(output)
        return SimpleNamespace(output_text=text)

    client = SimpleNamespace(interactions=SimpleNamespace(create=create))
    client.calls = calls
    return client


GOOD = {
    "criteria": [
        {"criterion": "Python", "score": 4, "rationale": "5 yıl Django deneyimi."},
        {"criterion": "İngilizce", "score": 2, "rationale": "Sınırlı kanıt."},
    ],
    "summary": "Güçlü backend adayı.",
}


def test_total_is_weighted_and_computed_by_code():
    # (4*5 + 2*1) / (5*5 + 5*1) = 22/30 = 73.33
    assert compute_total({"Python": 4, "İngilizce": 2}, {"Python": 5, "İngilizce": 1}) == 73.33


def test_total_bounds():
    w = {"A": 3, "B": 2}
    assert compute_total({"A": 0, "B": 0}, w) == 0
    assert compute_total({"A": 5, "B": 5}, w) == 100


def test_score_cv_happy_path_keeps_job_criteria_order_and_adds_weights():
    client = fake_client(GOOD)
    res = score_cv(client, job_title="Backend", job_description="...", criteria=CRITERIA, cv_text="CV")
    assert res.total_score == 73.33
    assert [s["criterion"] for s in res.criterion_scores] == ["Python", "İngilizce"]
    assert res.criterion_scores[0]["weight"] == 5 and res.criterion_scores[0]["max"] == 5
    assert res.summary == "Güçlü backend adayı."


def test_request_forces_json_schema_restricts_names_and_does_not_store_cv():
    client = fake_client(GOOD)
    score_cv(client, job_title="B", job_description="D", criteria=CRITERIA, cv_text="CV")
    call = client.calls[0]
    assert call["store"] is False  # CV'ler Google tarafında saklanmasın
    assert call["system_instruction"] == scoring.SYSTEM_PROMPT
    fmt = call["response_format"]
    assert fmt["mime_type"] == "application/json"
    schema = fmt["schema"]
    assert schema["$defs"]["CriterionScore"]["properties"]["criterion"]["enum"] == ["Python", "İngilizce"]
    assert schema["properties"]["criteria"]["minItems"] == 2


def test_cv_is_wrapped_as_untrusted_data_and_truncated(monkeypatch):
    monkeypatch.setattr(scoring.settings, "max_cv_chars", 10)
    prompt = scoring.build_user_prompt("B", "D", CRITERIA, "x" * 100)
    assert "<cv>\n" + "x" * 10 + "\n</cv>" in prompt
    assert "güvenilmeyen VERİ" in scoring.SYSTEM_PROMPT  # prompt injection uyarısı


def test_score_out_of_range_is_rejected():
    bad = {**GOOD, "criteria": [{**GOOD["criteria"][0], "score": 9}, GOOD["criteria"][1]]}
    with pytest.raises(ScoringError):
        validate_output(bad, CRITERIA)


def test_missing_or_unknown_criterion_is_rejected():
    missing = {**GOOD, "criteria": GOOD["criteria"][:1]}
    unknown = {**GOOD, "criteria": [GOOD["criteria"][0], {**GOOD["criteria"][1], "criterion": "Go"}]}
    duplicate = {**GOOD, "criteria": [GOOD["criteria"][0], GOOD["criteria"][0]]}
    for raw in (missing, unknown, duplicate):
        with pytest.raises(ScoringError):
            validate_output(raw, CRITERIA)


@pytest.mark.parametrize("bad_output", ["", "merhaba, JSON değil", "[1, 2]"])
def test_empty_or_non_json_reply_is_a_scoring_error(bad_output):
    with pytest.raises(ScoringError):
        score_cv(
            fake_client(bad_output),
            job_title="B", job_description="D", criteria=CRITERIA, cv_text="CV",
        )


def test_duplicate_criterion_names_rejected_by_job_schema():
    from pydantic import ValidationError

    from app.schemas.job import JobCreate

    with pytest.raises(ValidationError):
        JobCreate(title="t", description="d", criteria=[{"name": "Python"}, {"name": " python "}])


class _SdkError(Exception):
    """SDK hata ailelerinden birini taklit eder (status_code özniteliği)."""

    def __init__(self, msg, status_code):
        super().__init__(msg)
        self.status_code = status_code


def _raising_client(exc):
    def create(**kwargs):
        raise exc

    return SimpleNamespace(interactions=SimpleNamespace(create=create))


@pytest.mark.parametrize(
    "exc, is_auth",
    [
        (_SdkError("forbidden", 403), True),
        (_SdkError("API key not valid. Please pass a valid API key.", 400), True),
        (_SdkError("quota", 429), False),
        (_SdkError("boom", 500), False),
    ],
)
def test_sdk_errors_are_wrapped_and_auth_errors_detected(exc, is_auth):
    with pytest.raises(scoring.LLMCallError) as info:
        score_cv(
            _raising_client(exc),
            job_title="B", job_description="D", criteria=CRITERIA, cv_text="CV",
        )
    assert info.value.is_auth_error is is_auth
    assert info.value.status == exc.status_code
