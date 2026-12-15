from __future__ import annotations

import argparse
import json
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path

from reminder_agent import extract, pipeline

FIELDS = ("invoice_number", "customer_name", "customer_phone", "amount_due", "invoice_date", "due_date")


def same(a, b) -> bool:
    if a is None or b is None:
        return a is b
    if isinstance(b, float):
        return abs(float(a) - b) < 0.005
    return str(a).strip().lower() == str(b).strip().lower()


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["heuristic", "llm"], default="heuristic")
    ap.add_argument("--data", default="eval/data/invoices.jsonl")
    args = ap.parse_args()
    rows = [json.loads(l) for l in Path(args.data).read_text().splitlines()]
    use_llm = args.mode == "llm"
    hits = {f: 0 for f in FIELDS}
    sent = review = wrong = 0
    for r in rows:
        fields = extract.extract(r["text"]) if use_llm else extract.extract_heuristic(r["text"])
        for f in FIELDS:
            hits[f] += same(getattr(fields, f), r["truth"][f])
        today = date.fromisoformat(r["truth"]["due_date"]) + timedelta(days=3)
        result = pipeline.process(r["text"], today, use_llm=use_llm, dry_run=True)
        if isinstance(result, pipeline.NeedsReview):
            review += 1
        elif result is not None:
            sent += 1
            ok = result.amount == Decimal(str(r["truth"]["amount_due"])).quantize(Decimal("0.01")) and result.due.isoformat() == r["truth"]["due_date"]
            wrong += not ok
    n = len(rows)
    lines = [f"# Eval: {n} invoices, mode={args.mode}", "", "| field | accuracy |", "|---|---|"]
    lines += [f"| {f} | {hits[f] / n:.1%} |" for f in FIELDS]
    lines += [f"| **all fields (micro)** | **{sum(hits.values()) / (n * len(FIELDS)):.1%}** |", "",
              "| reminders sent | sent to review | sent with wrong amount or due date |", "|---|---|---|",
              f"| {sent} | {review} | {wrong} |"]
    report = "\n".join(lines)
    Path("eval/results").mkdir(exist_ok=True)
    Path(f"eval/results/{args.mode}.md").write_text(report + "\n")
    print(report)


if __name__ == "__main__":
    main()
