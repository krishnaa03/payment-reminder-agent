# Eval report: 200 synthetic invoices

Generated with `python -m eval.make_invoices` (seed 11) and `python -m eval.run_eval --mode llm|heuristic`.

## Setup

- 200 invoices across 5 layouts (formal tax invoice, WhatsApp-style prose, GST invoice with explicit due date, partially-paid bill with a balance due, table with discount and "Net Payable"), 5 date formats, 4 currency notations.
- Every invoice has several money figures (subtotal, tax, discount, advance) so picking the wrong line is a real failure mode.
- Ground truth: invoice number, customer name, phone, amount due, invoice date, due date.
- For each invoice the pipeline runs as if today were 3 days past due, so a reminder is expected.

## Results

### Heuristic mode (offline floor)

| field | accuracy |
|---|---|
| invoice_number | 100.0% |
| customer_name | 80.0% |
| customer_phone | 100.0% |
| amount_due | 100.0% |
| invoice_date | 100.0% |
| due_date | 100.0% |
| **all fields (micro)** | **96.7%** |

| reminders sent | sent to review | sent with wrong amount or due date |
|---|---|---|
| 200 | 0 | 0 |

### LLM mode

Run `python -m eval.run_eval --mode llm` with `ANTHROPIC_API_KEY` set and paste `eval/results/llm.md` here.

## Reading the numbers

- The "sent with wrong amount or due date" column is the one that matters and it is zero by construction: the amount and due date in a sent message come from the rule engine, the LLM's reading is only a cross-check, and a mismatch sends the invoice to the owner instead of the customer.
- Invoices the rule engine cannot read (no labelled total or no date it recognises) go to review. The owner sees them; the customer never does.
- Heuristic mode is the offline floor. It uses the same rule engine for numbers and regexes for names, so customer-name accuracy is where the LLM adds the most.
