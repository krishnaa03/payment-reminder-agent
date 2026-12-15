# Payment Reminder Agent for Small Businesses

An AI agent that helps Indian small businesses collect unpaid invoices over WhatsApp: it reads an invoice, works out what is due and when, and sends polite reminders with a Razorpay payment link on a fixed cadence. Taken from user research (1,200 Play Store reviews) through prototype to a 200-invoice eval.

**The one design rule: AI reads and writes words; rules own numbers.**

```
invoice text ─┬─ LLM (structured output) → customer, phone, invoice no.       ┐ cross-check:
              └─ rule engine (regex)     → amount due, due date, stage        ┘ disagree → owner review
                                                 │
LLM drafts tone with {{AMOUNT}} {{DUE_DATE}} {{LINK}}  (digits forbidden; invalid draft → fixed template)
                                                 │
code fills placeholders → re-parses message → only figure/date must equal the rule values → WhatsApp
```

## Results (200 synthetic invoices, 5 layouts)

| | heuristic (offline) | LLM |
|---|---|---|
| fields extracted correctly | 96.7% | run `--mode llm` |
| reminders sent with wrong amount or due date | **0 / 200** | **0 by construction** |

Details in [docs/eval-report.md](docs/eval-report.md). Why it is built this way: [docs/PRD.md](docs/PRD.md). Research: [docs/user-research.md](docs/user-research.md).

## Run it

```bash
uv venv -p 3.12 && uv pip install -e ".[dev]"
.venv/bin/python -m pytest
.venv/bin/python -m reminder_agent.pipeline examples/invoice.txt --today 2026-11-21 --no-llm   # offline
ANTHROPIC_API_KEY=... .venv/bin/python -m reminder_agent.pipeline examples/invoice.txt --today 2026-11-21
```

Add `--send` with `RAZORPAY_KEY_ID`, `RAZORPAY_KEY_SECRET`, `WHATSAPP_TOKEN`, `WHATSAPP_PHONE_ID` set to create a real link and send.

Eval and research:

```bash
.venv/bin/python -m eval.make_invoices && .venv/bin/python -m eval.run_eval --mode heuristic   # or --mode llm
.venv/bin/python -m research.scrape_reviews && .venv/bin/python -m research.classify_reviews --mode llm
```

## Layout

| path | what |
|---|---|
| `reminder_agent/rules.py` | amount, dates, cadence, INR formatting; no LLM anywhere |
| `reminder_agent/extract.py` | LLM structured extraction plus an offline heuristic twin |
| `reminder_agent/draft.py` | LLM drafter with placeholders, validator, and the final message guard |
| `reminder_agent/channels.py` | Razorpay Payment Links and WhatsApp Cloud API (dry-run without credentials) |
| `reminder_agent/pipeline.py` | ties it together; CLI |
| `eval/` | 200-invoice generator and eval runner |
| `research/` | Play Store scraper and LLM review classifier |
