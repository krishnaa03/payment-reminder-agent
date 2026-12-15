from __future__ import annotations

import re
from datetime import date, datetime, timedelta
from decimal import Decimal

MONEY = re.compile(r"(?:₹|Rs\.?|INR)\s*([\d,]+(?:\.\d{1,2})?)")
AMOUNT_LABEL = re.compile(
    r"(total\s*due|amount\s*due|balance\s*due|grand\s*total|net\s*payable|total\s*payable|amount\s*payable|please\s*pay|total)",
    re.I,
)
DATE = r"(\d{1,2}[/-]\d{1,2}[/-]\d{4}|\d{4}-\d{2}-\d{2}|\d{1,2}\s+[A-Za-z]{3,9},?\s+\d{4})"
DUE_DATE = re.compile(r"(?:due\s*(?:date|by|on)?|pay\s*by|payable\s*by)\s*[:\-]?\s*" + DATE, re.I)
INVOICE_DATE = re.compile(r"(?:invoice\s*date|dated|date)\s*[:\-]?\s*" + DATE, re.I)
TERMS = re.compile(r"(?:net\s*(\d+)|within\s*(\d+)\s*days)", re.I)
FORMATS = ("%d/%m/%Y", "%d-%m-%Y", "%Y-%m-%d", "%d %b %Y", "%d %B %Y", "%d %b, %Y", "%d %B, %Y")
STAGES = {-3: "upcoming", 0: "due_today", 3: "overdue_3", 7: "overdue_7", 14: "overdue_14"}
DEFAULT_TERMS_DAYS = 30


def parse_date(s: str) -> date | None:
    for fmt in FORMATS:
        try:
            return datetime.strptime(s.strip(), fmt).date()
        except ValueError:
            continue
    return None


def to_decimal(s: str) -> Decimal:
    return Decimal(s.replace(",", "")).quantize(Decimal("0.01"))


def money_figures(text: str) -> set[Decimal]:
    return {to_decimal(m) for m in MONEY.findall(text)}


def amount_due(text: str) -> Decimal | None:
    labelled = [line for line in text.splitlines() if AMOUNT_LABEL.search(line) and MONEY.search(line)]
    if not labelled:
        return None
    return to_decimal(MONEY.findall(labelled[-1])[-1])


def invoice_date(text: str) -> date | None:
    m = INVOICE_DATE.search(text)
    if m:
        return parse_date(m.group(1))
    found = [d for d in (parse_date(x) for x in re.findall(DATE, text)) if d]
    return min(found) if found else None


def due_date(text: str) -> date | None:
    m = DUE_DATE.search(text)
    if m:
        return parse_date(m.group(1))
    issued = invoice_date(text)
    if issued is None:
        return None
    t = TERMS.search(text)
    days = int(t.group(1) or t.group(2)) if t else DEFAULT_TERMS_DAYS
    return issued + timedelta(days=days)


def stage_for(today: date, due: date) -> str | None:
    return STAGES.get((today - due).days)


def format_inr(amount: Decimal) -> str:
    whole, _, frac = f"{amount:.2f}".partition(".")
    if len(whole) > 3:
        head, tail = whole[:-3], whole[-3:]
        head = re.sub(r"(\d)(?=(\d{2})+$)", r"\1,", head)
        whole = f"{head},{tail}"
    return f"₹{whole}.{frac}"


def format_date(d: date) -> str:
    return d.strftime("%d %b %Y")
