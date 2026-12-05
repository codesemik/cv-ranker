"""Compare human and model rankings from CSV using Spearman's rank correlation.

The model CSV uses candidate_id,model_score (the app's ranking export). The human
CSV uses candidate_id,human_rank. Lower human_rank is better; higher model_score
is better. Tied values receive average ranks.
"""
import argparse
import csv
import math
from pathlib import Path


def _ranks(values: list[float]) -> list[float]:
    order = sorted(range(len(values)), key=values.__getitem__)
    ranks = [0.0] * len(values)
    start = 0
    while start < len(order):
        end = start + 1
        while end < len(order) and values[order[end]] == values[order[start]]:
            end += 1
        average = (start + 1 + end) / 2
        for pos in range(start, end):
            ranks[order[pos]] = average
        start = end
    return ranks


def _correlation(left: list[float], right: list[float]) -> float:
    mean_left = sum(left) / len(left)
    mean_right = sum(right) / len(right)
    cov = sum((a - mean_left) * (b - mean_right) for a, b in zip(left, right))
    denom = math.sqrt(
        sum((a - mean_left) ** 2 for a in left)
        * sum((b - mean_right) ** 2 for b in right)
    )
    if denom == 0:
        raise ValueError("Sıralamalardan biri tüm satırlarda eşit; korelasyon tanımsız.")
    return cov / denom


def _read_rows(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8-sig") as source:
        reader = csv.DictReader(source)
        return [row for row in reader if row.get("candidate_id", "").strip()]


def evaluate(model_path: Path, human_path: Path | None = None) -> tuple[int, float]:
    model_rows = _read_rows(model_path)
    if human_path is None:
        required = {"candidate_id", "human_rank", "model_score"}
        if not model_rows or not required.issubset(model_rows[0]):
            raise ValueError(
                "Tek CSV kullanırken candidate_id,human_rank,model_score sütunları gerekli."
            )
        rows = model_rows
    else:
        human_rows = _read_rows(human_path)
        if not model_rows or "model_score" not in model_rows[0]:
            raise ValueError("Model CSV'sinde candidate_id ve model_score sütunları gerekli.")
        if not human_rows or "human_rank" not in human_rows[0]:
            raise ValueError("İnsan sıralaması CSV'sinde candidate_id ve human_rank gerekli.")
        by_id = {row["candidate_id"]: row for row in model_rows}
        if len(by_id) != len(model_rows):
            raise ValueError("Model CSV'sinde tekrarlanan candidate_id var.")
        if len({row["candidate_id"] for row in human_rows}) != len(human_rows):
            raise ValueError("İnsan sıralaması CSV'sinde tekrarlanan candidate_id var.")
        # Synthetic labels use stable filename stems (SYN-001); production exports
        # use UUIDs. Accept either as the human CSV key.
        model_refs = dict(by_id)
        for row in model_rows:
            filename = row.get("filename", "").strip()
            if filename:
                stem = Path(filename).stem
                if stem in model_refs and model_refs[stem] != row:
                    raise ValueError(f"Model CSV'sinde tekrarlanan dosya kimliği: {stem}")
                model_refs[stem] = row
        missing = [row["candidate_id"] for row in human_rows if row["candidate_id"] not in model_refs]
        if missing:
            raise ValueError(
                "Model sıralamasında eksik aday(lar): " + ", ".join(missing)
            )
        rows = [
            {**human, "model_score": model_refs[human["candidate_id"]]["model_score"]}
            for human in human_rows
        ]
    if len(rows) < 2:
        raise ValueError("En az iki CV satırı gerekli.")
    human = [float(row["human_rank"]) for row in rows]
    model = [float(row["model_score"]) for row in rows]
    return len(rows), _correlation(_ranks(human), _ranks([-score for score in model]))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model_csv", type=Path, help="Uygulamadan indirilen sıralama CSV'si")
    parser.add_argument("--human-csv", type=Path, help="candidate_id,human_rank CSV dosyası")
    args = parser.parse_args()
    count, rho = evaluate(args.model_csv, args.human_csv)
    print(f"CV sayısı: {count}")
    print(f"Spearman rho: {rho:.4f}")
    print("Not: Bu metrik insan sıralamasıyla uyumu ölçer; işe alım kalitesini tek başına ölçmez.")


if __name__ == "__main__":
    main()
