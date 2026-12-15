from datetime import date
from decimal import Decimal

import pytest

from reminder_agent import draft, rules

INVOICE = """TAX INVOICE
Invoice No: INV-2041    Date: 03/11/2026
Bill To: Ramesh Traders   Phone: +91 9876543210
Subtotal: Rs 12,400.00
GST 18%: Rs 2,232.00
Total Due: Rs 14,632.00
Payment Terms: Net 15
"""


def test_amount_is_the_labelled_total_not_the_subtotal():
    assert rules.amount_due(INVOICE) == Decimal("14632.00")


def test_due_date_from_terms():
    assert rules.due_date(INVOICE) == date(2026, 11, 18)
    assert rules.due_date("Invoice 7 dated 5 Nov 2026\nDue by 20 Nov 2026\nTotal ₹100") == date(2026, 11, 20)


def test_stage_schedule():
    due = date(2026, 11, 18)
    assert rules.stage_for(date(2026, 11, 15), due) == "upcoming"
    assert rules.stage_for(date(2026, 11, 25), due) == "overdue_7"
    assert rules.stage_for(date(2026, 11, 19), due) is None


def test_indian_grouping():
    assert rules.format_inr(Decimal("1234567.5")) == "₹12,34,567.50"


def test_llm_body_with_a_number_is_rejected():
    assert not draft.valid_body("Pay ₹500 by {{DUE_DATE}} {{AMOUNT}} {{LINK}}", "INV-1")
    assert draft.valid_body("Invoice INV-1 for {{AMOUNT}} due {{DUE_DATE}}: {{LINK}}", "INV-1")


def test_render_guard_blocks_wrong_amount():
    body = "Invoice INV-1 for {{AMOUNT}} due {{DUE_DATE}}: {{LINK}}"
    msg = draft.render(body, Decimal("14632.00"), date(2026, 11, 18), "https://rzp.io/l/x")
    assert "₹14,632.00" in msg and "18 Nov 2026" in msg
    with pytest.raises(ValueError):
        draft.verify(msg.replace("₹14,632.00", "₹14,632.00 (or ₹14,000)"), Decimal("14632.00"), date(2026, 11, 18))
