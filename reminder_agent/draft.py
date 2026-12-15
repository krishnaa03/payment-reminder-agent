from __future__ import annotations

import re
from datetime import date
from string import Template
from decimal import Decimal

from . import llm, rules

PLACEHOLDERS = ("{{AMOUNT}}", "{{DUE_DATE}}", "{{LINK}}")

TEMPLATES = {
    "upcoming": "Hi $customer, a gentle reminder from $business: invoice $invoice for {{AMOUNT}} is due on {{DUE_DATE}}. You can pay here: {{LINK}}. Thank you!",
    "due_today": "Hi $customer, invoice $invoice from $business for {{AMOUNT}} is due today ({{DUE_DATE}}). Pay in one tap: {{LINK}}. Thanks!",
    "overdue_3": "Hi $customer, invoice $invoice from $business for {{AMOUNT}} was due on {{DUE_DATE}}. Please clear it when you can: {{LINK}}. Thank you.",
    "overdue_7": "Hi $customer, invoice $invoice from $business for {{AMOUNT}} is a week past its due date ({{DUE_DATE}}). Please pay at the earliest: {{LINK}}. Reply here if you need anything.",
    "overdue_14": "Hi $customer, invoice $invoice from $business for {{AMOUNT}} has been pending since {{DUE_DATE}}. Kindly settle it today: {{LINK}}. Call us if there is any issue with this invoice.",
}

SYSTEM = """You write short WhatsApp payment reminders for Indian small businesses: warm, respectful, 2-3 sentences, no emojis.
You never write any number, amount, or date yourself. Use exactly these placeholders once each: {{AMOUNT}}, {{DUE_DATE}}, {{LINK}}.
Output only the message text."""


def valid_body(body: str, invoice: str) -> bool:
    stripped = body.replace(invoice, "")
    return all(p in body for p in PLACEHOLDERS) and not re.search(r"\d", stripped)


def draft(customer: str, business: str, invoice: str, stage: str, use_llm: bool) -> str:
    fallback = Template(TEMPLATES[stage]).substitute(customer=customer, business=business, invoice=invoice)
    if not use_llm:
        return fallback
    body = llm.text(SYSTEM, f"Customer: $customer\nBusiness: $business\nInvoice: $invoice\nStage: {stage.replace('_', ' ')}")
    return body if valid_body(body, invoice) else fallback


def render(body: str, amount: Decimal, due: date, link: str) -> str:
    message = body.replace("{{AMOUNT}}", rules.format_inr(amount)).replace("{{DUE_DATE}}", rules.format_date(due)).replace("{{LINK}}", link)
    verify(message, amount, due)
    return message


def verify(message: str, amount: Decimal, due: date) -> None:
    if rules.money_figures(message) != {amount}:
        raise ValueError(f"message amounts {rules.money_figures(message)} != {amount}")
    dates = {rules.parse_date(d) for d in re.findall(rules.DATE, message)}
    if dates != {due}:
        raise ValueError(f"message dates {dates} != {due}")
