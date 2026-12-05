"""Best-effort Turkish CV PII masking before text reaches embeddings or the LLM."""
from functools import lru_cache
import re


_EMAIL = re.compile(r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b", re.I)
_TCKN_CANDIDATE = re.compile(r"(?<!\d)([1-9]\d{10})(?!\d)")
_PHONE_CANDIDATE = re.compile(r"(?<!\w)(?:\+?90[\s().-]*)?(?:0[\s().-]*)?5\d{2}(?:[\s().-]*\d){7}(?!\w)")


def _valid_tckn(value: str) -> bool:
    digits = [int(ch) for ch in value]
    return (
        digits[0] != 0
        and (sum(digits[0:9:2]) * 7 - sum(digits[1:8:2])) % 10 == digits[9]
        and sum(digits[:10]) % 10 == digits[10]
    )


@lru_cache(maxsize=1)
def _name_nlp():
    try:
        import spacy

        return spacy.load("xx_ent_wiki_sm")
    except (ImportError, OSError):
        return None


def mask_pii(text: str) -> str:
    """Mask common contact identifiers and detected person names in extracted CV text.

    Detection is deliberately conservative and best-effort; it is not a guarantee that
    every identifying detail is removed. Raw text remains available only to the owner.
    """
    if not text:
        return text
    text = _EMAIL.sub("[EMAIL]", text)
    text = _TCKN_CANDIDATE.sub(lambda m: "[TCKN]" if _valid_tckn(m.group(1)) else m.group(1), text)
    text = _PHONE_CANDIDATE.sub("[PHONE]", text)

    # Catch explicit labels even if the optional NER model is unavailable.
    text = re.sub(
        r"(?im)(\b(?:ad\s*soyad|isim|name)\s*[:\-]\s*)([A-Za-zÀ-ÖØ-öø-ÿÇĞİÖŞÜçğıöşü'’.-]+(?:\s+[A-Za-zÀ-ÖØ-öø-ÿÇĞİÖŞÜçğıöşü'’.-]+){1,3})",
        r"\1[NAME]", text,
    )
    nlp = _name_nlp()
    if nlp is not None:
        entities = sorted(
            (ent.start_char, ent.end_char)
            for ent in nlp(text).ents
            if ent.label_ in {"PER", "PERSON"}
        )
        for start, end in reversed(entities):
            text = text[:start] + "[NAME]" + text[end:]
    return text
