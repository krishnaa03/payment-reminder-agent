# PRD: Payment Reminder Agent for Small Businesses

**Status:** prototype validated on 200 invoices · **Owner:** Krishna Saraf · **Last updated:** Dec 2026

## 1. Problem

Indian small businesses sell on credit and collect later. The collection step is where money leaks: the owner forgets who owes what, feels awkward chasing a regular customer, and when they do ask there is no one-tap way to pay. Khatabook, Vyapar and OkCredit digitised the ledger but the reminder is still a manual, uncomfortable message the owner has to write.

Evidence: a mined set of 1,200 Play Store reviews of those three apps, classified by an LLM into collection-failure reasons (see [user-research.md](user-research.md)). The top reasons are "forgot to follow up" and "no easy way to pay", ahead of disputes and app reliability.

## 2. Goal

Collect more of what is owed, sooner, without the owner writing a single message, and without ever sending a customer a wrong amount or date.

## 3. Users

- **Owner** (primary): kirana, boutique, hardware, small distributor. Uses WhatsApp all day. Will forward an invoice photo or text.
- **Customer** (receives the reminder): expects a polite message from a business they know, with a link they can pay from.

## 4. Solution

An agent that takes an invoice, works out what is due and when, and sends polite WhatsApp reminders with a Razorpay payment link on a fixed cadence (3 days before due, on the day, 3/7/14 days after).

**The one design rule:** AI reads and writes words; rules own numbers.

| Step | Who does it | Why |
|---|---|---|
| Read invoice fields (customer, phone, invoice number) | LLM (structured output) | layouts vary wildly; this is what LLMs are good at |
| Amount due and due date | rule engine on the raw text | a wrong number costs the owner a customer; this must be deterministic and auditable |
| Cross-check | pipeline | if the LLM's amount disagrees with the rule engine, the invoice goes to the owner for review instead of out to the customer |
| Draft the message | LLM, with `{{AMOUNT}}` `{{DUE_DATE}}` `{{LINK}}` placeholders | tone matters; the LLM is forbidden from writing digits, and a draft with digits is replaced by a fixed template |
| Fill placeholders, verify, send | code | the final message is re-parsed; the only money figure and date in it must equal the rule engine's values, else nothing is sent |

Payment link: Razorpay Payment Links API. Channel: WhatsApp Cloud API. Both are dry-run unless credentials are set.

## 5. Success metrics

| Metric | Target | Result |
|---|---|---|
| Fields extracted correctly | ≥ 95% | see [eval-report.md](eval-report.md) |
| Reminders sent with a wrong amount or due date | 0 | 0 of 200 sent |
| Invoices routed to owner review | < 20% | tracked |
| Collection: days-to-paid vs. no reminder | measure in pilot | n/a |

## 6. Rollout

1. Dry-run on the owner's own invoices; show the drafts, send nothing.
2. Owner approves each message for the first week (one-tap approve on WhatsApp).
3. Auto-send for invoices the rule engine is confident about; review queue for the rest.

## 7. Open questions

- Hindi and Hinglish drafts: the drafter prompt supports it, the eval does not yet.
- Image invoices: pass the photo to the model for field extraction; the rule engine then needs OCR text. Out of scope for the prototype.
- Escalation after 14 days: hand over to the owner rather than keep nagging.
