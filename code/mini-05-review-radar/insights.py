"""
insights.py - turns the analysed reviews into tables for the dashboard.
Plain pandas, no Azure calls: easy to test and free to re-run.
"""

from collections import Counter

import pandas as pd

# Fixed order, used by every chart and table. Colour follows the label, never the rank.
SENTIMENTS = ["positive", "neutral", "negative", "mixed"]
# Checked with a colour-blindness validator: green, blue, red, purple
SENTIMENT_COLOURS = ["#1e7d4f", "#3b6fb0", "#c0392b", "#9a5bb8"]


def analysed(results: list[dict]) -> list[dict]:
    """Only the reviews that made it through the whole pipeline."""
    return [r for r in results if r["sentiment"]]


def headline_numbers(results: list[dict]) -> dict:
    done = analysed(results)
    count = Counter(r["sentiment"] for r in done)
    total = len(done) or 1
    return {
        "analysed": len(done),
        "skipped": len(results) - len(done),
        "positive_pct": round(100 * count["positive"] / total),
        "negative_pct": round(100 * count["negative"] / total),
        "with_pii": sum(1 for r in done if r["pii"]),
        "languages": sorted({r["language_name"] for r in done if r["language_name"]}),
    }


def sentiment_by_product(results: list[dict]) -> pd.DataFrame:
    """One row per product, one column per sentiment (review counts)."""
    rows = [{"product": r["product"], "sentiment": r["sentiment"]} for r in analysed(results)]
    if not rows:
        return pd.DataFrame(columns=["product", *SENTIMENTS])
    df = pd.DataFrame(rows)
    table = pd.crosstab(df["product"], df["sentiment"])
    table = table.reindex(columns=SENTIMENTS, fill_value=0)
    # Worst first: sort by share of negative reviews so problems sit at the top
    table["_neg_share"] = table["negative"] / table.sum(axis=1)
    table = table.sort_values("_neg_share", ascending=False).drop(columns="_neg_share")
    return table.reset_index()


def top_key_phrases(results: list[dict], product: str | None = None, limit: int = 12) -> pd.DataFrame:
    counter = Counter(
        phrase.lower()
        for r in analysed(results) if product in (None, r["product"])
        for phrase in r["key_phrases"]
    )
    return pd.DataFrame(counter.most_common(limit), columns=["key phrase", "reviews"])


def aspect_table(results: list[dict], product: str | None = None) -> pd.DataFrame:
    """Opinion mining rolled up: for each aspect (e.g. 'cap', 'delivery') how often it is praised or criticised."""
    rows = [
        {"aspect": a["target"], "sentiment": a["sentiment"], "words": ", ".join(a["assessments"])}
        for r in analysed(results) if product in (None, r["product"])
        for a in r["aspects"]
    ]
    if not rows:
        return pd.DataFrame(columns=["aspect", "positive", "negative", "mentions", "example words"])
    df = pd.DataFrame(rows)
    table = pd.crosstab(df["aspect"], df["sentiment"]).reindex(columns=["positive", "negative"], fill_value=0)
    table["mentions"] = df.groupby("aspect").size()
    # e.g. aspect "cap" -> "broke, cheap"
    table["example words"] = df.groupby("aspect")["words"].apply(
        lambda s: ", ".join(sorted({w for x in s for w in x.split(", ") if w})))
    return table.sort_values(["negative", "mentions"], ascending=False).reset_index()


def agreement(results: list[dict], labels: dict[str, str]) -> tuple[pd.DataFrame, int]:
    """Compare the Language service's sentiment with the LLM's label for the same redacted review."""
    rows = []
    for r in analysed(results):
        if r["review_id"] in labels:
            rows.append({
                "review": r["review_id"], "stars": r["rating"],
                "language service": r["sentiment"], "LLM": labels[r["review_id"]],
                "agree": r["sentiment"] == labels[r["review_id"]],
            })
    df = pd.DataFrame(rows)
    pct = round(100 * df["agree"].mean()) if len(df) else 0
    return df, pct
