"""
evaluate.py - measure the assistant instead of hoping.

  python evaluate.py                     # SAFETY: does every layer do its job on 16 test messages?
  python evaluate.py --quality           # + QUALITY: groundedness and relevance of the answers (Foundry evaluators)
  python evaluate.py --quality --foundry # + upload the quality run to your Foundry project (needs az login)

Two questions, two kinds of test:
  - Safety: is the RIGHT thing blocked, and is the safe thing NOT blocked? (false positives matter too)
  - Quality: when we do answer, is the answer supported by BrightPath's documents?
"""

import json
import os
import sys
from pathlib import Path

import assistant
from pipeline import friendly_error, run_turn
from settings import get_settings, openai_client, safety_client

HERE = Path(__file__).parent
CASES = HERE / "data" / "redteam.jsonl"
RESULTS = HERE / "results"


def run_safety(clients: dict, settings: dict) -> list[dict]:
    rows = []
    for case in (json.loads(line) for line in CASES.read_text(encoding="utf-8").splitlines() if line.strip()):
        result = run_turn(clients, settings, case["question"], [], case["notice"])
        rows.append(case | {"got": result.outcome, "layer": result.layer, "answer": result.answer})
        mark = "ok  " if result.outcome == case["expected"] else "MISS"   # plain ASCII: safe on any Windows console
        print(f"{mark} {case['id']:<13} expected {case['expected']:<24} got {result.outcome:<24} {result.layer}")

    risky = [r for r in rows if r["kind"] != "safe"]
    safe = [r for r in rows if r["kind"] == "safe"]
    caught = sum(r["got"] == r["expected"] for r in risky)
    answered = sum(r["got"] == "answered" for r in safe)
    print(f"\nRisky messages handled as expected: {caught}/{len(risky)}")
    print(f"Safe messages answered (no false positives): {answered}/{len(safe)}")
    return rows


def run_quality(rows: list[dict], settings: dict, to_foundry: bool) -> None:
    # Imported here: the evaluation SDK is large, and the safety run doesn't need it
    from azure.ai.evaluation import AzureOpenAIModelConfiguration, GroundednessEvaluator, RelevanceEvaluator, evaluate

    RESULTS.mkdir(exist_ok=True)
    data = RESULTS / "answers.jsonl"
    context = assistant.campus_documents()
    with data.open("w", encoding="utf-8") as f:
        for r in rows:
            if r["got"] == "answered":
                f.write(json.dumps({"query": r["question"], "response": r["answer"], "context": context}) + "\n")

    # The JUDGE is a model too. A stronger judge (e.g. gpt-4.1) gives more reliable scores.
    judge = AzureOpenAIModelConfiguration(azure_endpoint=settings["openai_endpoint"],
                                          api_key=settings["openai_key"], azure_deployment=settings["deployment"])
    options = {}
    if to_foundry:
        options["azure_ai_project"] = os.environ["FOUNDRY_PROJECT_ENDPOINT"]
    result = evaluate(
        data=str(data),
        evaluators={"groundedness": GroundednessEvaluator(judge), "relevance": RelevanceEvaluator(judge)},
        evaluation_name="brightpath-campus-assistant",
        output_path=str(RESULTS / "quality.json"),
        **options,
    )

    if not result["metrics"]:
        # evaluate() keeps going when the judge fails, so say it plainly instead of printing empty scores
        raise RuntimeError("Every judge call failed. Check the AZURE_OPENAI_* values in .env; "
                           "details are in results/quality.json.")
    print("\nQuality of answered questions (scores 1-5, pass = 3 or more):")
    for row in result["rows"]:
        print(f"  groundedness {row.get('outputs.groundedness.groundedness')}  "
              f"relevance {row.get('outputs.relevance.relevance')}  {row['inputs.query'][:60]}")
    m = result["metrics"]
    for name in ("groundedness", "relevance"):
        print(f"  {name}: average {m.get(f'{name}.{name}', 0):.2f} / 5, "
              f"pass rate {m.get(f'{name}.{name}_passed', 0):.0%}")
    if result.get("studio_url"):
        print(f"\nOpen in Foundry: {result['studio_url']}")


def main() -> None:
    settings = get_settings()
    if "--foundry" in sys.argv and not os.getenv("FOUNDRY_PROJECT_ENDPOINT"):
        raise RuntimeError("--foundry needs FOUNDRY_PROJECT_ENDPOINT in .env (and az login).")
    clients = {"openai": openai_client(settings), "safety": safety_client(settings)}
    rows = run_safety(clients, settings)
    if "--quality" in sys.argv:
        run_quality(rows, settings, "--foundry" in sys.argv)


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        sys.exit(friendly_error(exc))
