from __future__ import annotations

import re

from pydantic import BaseModel

from . import llm

SYSTEM = """You read invoices sent by Indian small businesses and extract fields.
Copy values exactly as written; do not compute anything. Use ISO dates (YYYY-MM-DD).
amount_due is the final payable amount after tax and discounts. If a field is absent, use null."""


class InvoiceFields(BaseModel):
    invoice_number: str | None
    customer_name: str | None
    customer_phone: str | None
    amount_due: float | None
    invoice_date: str | None
    due_date: str | None


PHONE = re.compile(r"(?:\+91[\s-]?)?([6-9]\d{9})")
INVOICE_NO = re.compile(r"(?:invoice\s*(?:no|number|#)?|inv|bill\s*no)[\s.:#-]*([A-Z]{0,4}[-/]?\d{2,6}[A-Z0-9/-]*)", re.I)
CUSTOMER = re.compile(r"(?:bill\s*to|customer|to|for|billed\s*to)\s*[:\-]?\s*([A-Z][A-Za-z&.' ]{2,40}?)(?=\s*(?:\(|,|\n|ph|phone|mobile|$))", re.I | re.M)


def extract(text: str) -> InvoiceFields:
    return llm.structured(SYSTEM, text, InvoiceFields)


def extract_heuristic(text: str) -> InvoiceFields:
    from . import rules

    phone = PHONE.search(text)
    inv = INVOICE_NO.search(text)
    cust = CUSTOMER.search(text)
    amt = rules.amount_due(text)
    issued, due = rules.invoice_date(text), rules.due_date(text)
    return InvoiceFields(
        invoice_number=inv.group(1).strip() if inv else None,
        customer_name=cust.group(1).strip() if cust else None,
        customer_phone=phone.group(1) if phone else None,
        amount_due=float(amt) if amt is not None else None,
        invoice_date=issued.isoformat() if issued else None,
        due_date=due.isoformat() if due else None,
    )
