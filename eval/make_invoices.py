from __future__ import annotations

import json
import random
from datetime import date, timedelta
from pathlib import Path

from reminder_agent.rules import format_inr

FIRST = ["Ramesh", "Priya", "Arjun", "Sunita", "Vikram", "Meena", "Farhan", "Kavita", "Deepak", "Anjali", "Rohit", "Nazia"]
BIZ = ["Traders", "Boutique", "Electricals", "Agencies", "Enterprises", "Stores", "Textiles", "Hardware", "Bakers", "Motors"]
ITEMS = ["Cotton sarees", "LED bulbs 9W", "Cement bags", "Printer cartridges", "Steel pipes", "Packaging boxes", "Paint 20L", "Kurta sets"]
DATE_FMTS = ("%d/%m/%Y", "%d-%m-%Y", "%Y-%m-%d", "%d %b %Y", "%d %B %Y")


def inr(amount: float, style: str) -> str:
    plain = f"{amount:,.2f}"
    return {"rs": f"Rs {plain}", "rs.": f"Rs. {plain}", "inr": f"INR {plain}", "sym": format_inr(__import__("decimal").Decimal(str(amount)))}[style]


def layout_formal(t, rng, fmt, style):
    return (f"TAX INVOICE\nInvoice No: {t['invoice_number']}    Date: {t['invoice_date'].strftime(fmt)}\n"
            f"Bill To: {t['customer_name']}   Phone: +91 {t['customer_phone']}\n"
            f"{t['item']} x {t['qty']}\nSubtotal: {inr(t['subtotal'], style)}\nGST 18%: {inr(t['gst'], style)}\n"
            f"Total Due: {inr(t['amount_due'], style)}\nPayment Terms: Net {t['terms']}\n")


def layout_whatsapp(t, rng, fmt, style):
    return (f"Hi, sharing invoice #{t['invoice_number']} dated {t['invoice_date'].strftime(fmt)} for {t['customer_name']} "
            f"(ph {t['customer_phone']}). {t['item']}, {t['qty']} pcs. Amount payable {inr(t['amount_due'], style)}, "
            f"pay by {t['due_date'].strftime(fmt)}. Thanks!\n")


def layout_gst(t, rng, fmt, style):
    return (f"GST INVOICE   Bill No {t['invoice_number']}\nInvoice Date: {t['invoice_date'].strftime(fmt)}   Due Date: {t['due_date'].strftime(fmt)}\n"
            f"Customer: {t['customer_name']}, Mobile: {t['customer_phone']}\nHSN 5208  {t['item']}  Qty {t['qty']}\n"
            f"Taxable Value: {inr(t['subtotal'], style)}\nCGST 9%: {inr(t['gst']/2, style)}\nSGST 9%: {inr(t['gst']/2, style)}\n"
            f"Grand Total: {inr(t['amount_due'], style)}\n")


def layout_partial(t, rng, fmt, style):
    paid = round(t["subtotal"] + t["gst"], 2)
    total = round(paid + t["amount_due"], 2)
    return (f"Bill no. {t['invoice_number']}  dated {t['invoice_date'].strftime(fmt)}\nTo: {t['customer_name']}\nContact: {t['customer_phone']}\n"
            f"Goods: {t['item']}\nTotal: {inr(total, style)}\nAdvance received: {inr(paid, style)}\n"
            f"Balance Due: {inr(t['amount_due'], style)}\nDue on {t['due_date'].strftime(fmt)}\n")


def layout_table(t, rng, fmt, style):
    disc = round(t["subtotal"] * 0.05, 2)
    return (f"{t['customer_name']}\nINV {t['invoice_number']} | {t['invoice_date'].strftime(fmt)} | Mob {t['customer_phone']}\n"
            f"| {t['item']} | {t['qty']} | {inr(t['subtotal'] + disc, style)} |\n| Discount | | {inr(disc, style)} |\n"
            f"| GST | | {inr(t['gst'], style)} |\n| Net Payable | | {inr(t['amount_due'], style)} |\nPlease pay within {t['terms']} days.\n")


LAYOUTS = (layout_formal, layout_whatsapp, layout_gst, layout_partial, layout_table)


def make(n: int = 200, seed: int = 11) -> list[dict]:
    rng = random.Random(seed)
    out = []
    for i in range(n):
        subtotal = round(rng.uniform(800, 90000), 2)
        gst = round(subtotal * 0.18, 2)
        issued = date(2026, 10, 1) + timedelta(days=rng.randint(0, 60))
        terms = rng.choice([7, 15, 30])
        truth = {
            "invoice_number": f"{rng.choice(['INV', 'A', 'B', 'SB'])}-{rng.randint(100, 9999)}",
            "customer_name": f"{rng.choice(FIRST)} {rng.choice(BIZ)}",
            "customer_phone": f"{rng.choice('6789')}{rng.randint(100000000, 999999999)}",
            "amount_due": round(subtotal + gst, 2),
            "invoice_date": issued, "due_date": issued + timedelta(days=terms),
            "subtotal": subtotal, "gst": gst, "terms": terms, "item": rng.choice(ITEMS), "qty": rng.randint(1, 40),
        }
        if LAYOUTS[i % 5] is layout_partial:
            truth["amount_due"] = round(rng.uniform(500, subtotal), 2)
        text = LAYOUTS[i % 5](truth, rng, rng.choice(DATE_FMTS), rng.choice(["rs", "rs.", "inr", "sym"]))
        keep = {k: (v.isoformat() if isinstance(v, date) else v) for k, v in truth.items()
                if k in ("invoice_number", "customer_name", "customer_phone", "amount_due", "invoice_date", "due_date")}
        out.append({"id": f"inv{i:03d}", "layout": LAYOUTS[i % 5].__name__, "text": text, "truth": keep})
    return out


if __name__ == "__main__":
    rows = make()
    Path("eval/data/invoices.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows))
    print(f"wrote {len(rows)} invoices")
