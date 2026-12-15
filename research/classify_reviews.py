from __future__ import annotations

import argparse
import json
import re
from collections import Counter
from pathlib import Path

from pydantic import BaseModel

from reminder_agent import llm

REASONS = {
    "FORGOT_TO_FOLLOW_UP": ["forgot", "forget", "remind", "reminder", "track", "follow up"],
    "AWKWARD_TO_ASK": ["awkward", "shy", "hesitat", "relationship", "embarrass", "ask for money"],
    "NO_RECORD_OF_DUES": ["record", "entry", "udhar", "khata", "ledger", "lost data", "data gone"],
    "CUSTOMER_DISPUTES_AMOUNT": ["dispute", "deny", "wrong amount", "doesn't agree", "argu"],
    "NO_EASY_WAY_TO_PAY": ["payment link", "upi", "pay online", "collect", "qr"],
    "REMINDERS_IGNORED": ["ignore", "no response", "not paying", "doesn't pay", "still not paid"],
    "APP_RELIABILITY": ["crash", "bug", "slow", "login", "otp", "not working", "sync"],
    "NOT_ABOUT_COLLECTION": [],
}

SYSTEM = f"""You classify Play Store reviews of Indian bookkeeping apps (Khatabook, Vyapar, OkCredit).
For each review, pick the ONE reason it reveals for why the business struggles to collect money owed, from:
{json.dumps(list(REASONS))}
Use NOT_ABOUT_COLLECTION when the review is about anything else (UI, pricing, praise)."""


class Label(BaseModel):
    index: int
    reason: str


class Labels(BaseModel):
    labels: list[Label]


def classify_llm(texts: list[str]) -> list[str]:
    out = []
    for start in range(0, len(texts), 25):
        batch = texts[start:start + 25]
        user = "\n".join(f"[{i}] {t}" for i, t in enumerate(batch))
        got = {l.index: l.reason for l in llm.structured(SYSTEM, user, Labels).labels}
        out += [got.get(i, "NOT_ABOUT_COLLECTION") for i in range(len(batch))]
    return out


def classify_keyword(texts: list[str]) -> list[str]:
    def one(t: str) -> str:
        t = t.lower()
        for reason, kws in REASONS.items():
            if any(re.search(k, t) for k in kws):
                return reason
        return "NOT_ABOUT_COLLECTION"
    return [one(t) for t in texts]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["llm", "keyword"], default="llm")
    ap.add_argument("--data", default="research/data/reviews.jsonl")
    args = ap.parse_args()
    rows = [json.loads(l) for l in Path(args.data).read_text().splitlines()]
    texts = [r["text"] for r in rows]
    labels = classify_llm(texts) if args.mode == "llm" else classify_keyword(texts)
    counts = Counter(labels)
    relevant = sum(v for k, v in counts.items() if k != "NOT_ABOUT_COLLECTION")
    lines = [f"| rank | reason | reviews | share of collection-related |", "|---|---|---|---|"]
    for rank, (reason, n) in enumerate(counts.most_common(), 1):
        if reason != "NOT_ABOUT_COLLECTION":
            lines.append(f"| {rank} | {reason} | {n} | {n / relevant:.0%} |")
    lines.append(f"\n{len(rows)} reviews, {relevant} about collection, mode={args.mode}")
    table = "\n".join(lines)
    Path("research/data/ranked_reasons.md").write_text(table + "\n")
    print(table)


if __name__ == "__main__":
    main()
