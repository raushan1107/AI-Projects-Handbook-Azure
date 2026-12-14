"""
evaluate.py - measure retrieval quality instead of guessing.

Run:  python evaluate.py              (keyword vs vector vs hybrid)
      python evaluate.py --semantic   (adds hybrid + semantic ranker)

For each test question we know which document SHOULD be found (data/eval.jsonl).
  hit@1  the right document is the top result
  hit@5  the right document is somewhere in the top 5
  MRR    mean reciprocal rank: 1 if first, 0.5 if second, 0.33 if third... averaged
No answers are generated, so this is fast and cheap (one embedding per question).
"""

import argparse
import json
import sys
from pathlib import Path

from rag import MODES, friendly_error, retrieve
from settings import get_settings, openai_client, search_client

EVAL_FILE = Path(__file__).parent / "data" / "eval.jsonl"


def score(ranked_sources: list[str], expected: str) -> tuple[int, int, float]:
    if expected not in ranked_sources:
        return 0, 0, 0.0
    rank = ranked_sources.index(expected) + 1
    return int(rank == 1), 1, 1 / rank


def main() -> None:
    sys.stdout.reconfigure(errors="replace")
    parser = argparse.ArgumentParser()
    parser.add_argument("--semantic", action="store_true", help="also test hybrid + semantic ranker")
    args = parser.parse_args()

    settings = get_settings()
    search, oai = search_client(settings), openai_client(settings)
    cases = [json.loads(line) for line in EVAL_FILE.read_text(encoding="utf-8").splitlines() if line.strip()]
    runs = [(mode, False) for mode in MODES] + ([("hybrid", True)] if args.semantic else [])

    print(f"{len(cases)} questions\n")
    print(f"{'mode':<18}{'hit@1':>8}{'hit@5':>8}{'MRR':>8}")
    misses = {}
    for mode, semantic in runs:
        label = mode + (" + semantic" if semantic else "")
        totals = [0, 0, 0.0]
        for case in cases:
            chunks = retrieve(search, oai, settings["embedding_deployment"], case["question"], mode, top=5, semantic=semantic)
            result = score([c["source"] for c in chunks], case["expected_source"])
            totals = [t + r for t, r in zip(totals, result)]
            if not result[1]:
                misses.setdefault(label, []).append(case["question"])
        n = len(cases)
        print(f"{label:<18}{totals[0] / n:>8.0%}{totals[1] / n:>8.0%}{totals[2] / n:>8.2f}")

    for label, questions in misses.items():
        print(f"\nMissed by {label}:")
        for q in questions:
            print(f"  - {q}")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(friendly_error(exc))
        sys.exit(1)
