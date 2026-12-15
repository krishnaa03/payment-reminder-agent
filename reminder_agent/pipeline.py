from __future__ import annotations

import argparse
import sys
from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from . import channels, draft, extract, rules


@dataclass
class Reminder:
    to: str
    stage: str
    amount: Decimal
    due: date
    link: str
    message: str


@dataclass
class NeedsReview:
    reason: str
    fields: extract.InvoiceFields


def process(text: str, today: date, business: str = "Our Shop", use_llm: bool = True, dry_run: bool = True):
    fields = extract.extract(text) if use_llm else extract.extract_heuristic(text)
    amount, due = rules.amount_due(text), rules.due_date(text)
    if amount is None or due is None:
        return NeedsReview("rules could not find a labelled total or a due date", fields)
    if fields.amount_due is not None and Decimal(str(fields.amount_due)).quantize(Decimal("0.01")) != amount:
        return NeedsReview(f"model read {fields.amount_due} but rules found {amount}", fields)
    if not fields.customer_phone:
        return NeedsReview("no customer phone number", fields)
    stage = rules.stage_for(today, due)
    if stage is None:
        return None
    invoice = fields.invoice_number or "your invoice"
    link = channels.create_payment_link(amount, fields.customer_name or "", fields.customer_phone, invoice, dry_run)
    body = draft.draft(fields.customer_name or "there", business, invoice, stage, use_llm)
    message = draft.render(body, amount, due, link)
    return Reminder(fields.customer_phone, stage, amount, due, link, message)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("invoice", help="path to invoice text file, or - for stdin")
    ap.add_argument("--today", default=str(date.today()))
    ap.add_argument("--business", default="Our Shop")
    ap.add_argument("--no-llm", action="store_true", help="heuristic extraction and fixed templates")
    ap.add_argument("--send", action="store_true", help="actually create the link and send on WhatsApp")
    args = ap.parse_args()
    text = sys.stdin.read() if args.invoice == "-" else open(args.invoice).read()
    result = process(text, date.fromisoformat(args.today), args.business, not args.no_llm, not args.send)
    if result is None:
        print("no reminder due today")
    elif isinstance(result, NeedsReview):
        print(f"NEEDS REVIEW: {result.reason}\n{result.fields}")
    else:
        print(f"[{result.stage}] -> {result.to}\n{result.message}")
        if args.send:
            print(channels.send_whatsapp(result.to, result.message, dry_run=False))


if __name__ == "__main__":
    main()
