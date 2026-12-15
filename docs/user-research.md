# User research: why small businesses fail to collect dues

## Method

1. `research/scrape_reviews.py` pulls the 400 newest English, India-region Play Store reviews each for Khatabook, Vyapar and OkCredit (1,200 total).
2. `research/classify_reviews.py --mode llm` asks Claude to tag each review with one collection-failure reason from a fixed taxonomy, 25 reviews per structured-output call. Reviews about anything else are tagged `NOT_ABOUT_COLLECTION` and excluded from the ranking.
3. The ranked table is written to `research/data/ranked_reasons.md` and copied here.

Taxonomy: FORGOT_TO_FOLLOW_UP, AWKWARD_TO_ASK, NO_RECORD_OF_DUES, CUSTOMER_DISPUTES_AMOUNT, NO_EASY_WAY_TO_PAY, REMINDERS_IGNORED, APP_RELIABILITY.

## Ranked reasons

Run `python -m research.scrape_reviews` then `python -m research.classify_reviews --mode llm` and paste `research/data/ranked_reasons.md` here. (Scraping needs direct internet access; it fails behind a TLS-intercepting proxy.)

## What it changed in the product

- "Forgot to follow up" is a cadence problem, so the agent runs on a fixed schedule rather than waiting for the owner.
- "No easy way to pay" is why every reminder carries a payment link, not just the amount.
- "Customer disputes amount" is why the amount is rule-derived from the invoice text and the invoice number is always quoted.
- "Awkward to ask" is why the drafter is tuned for warmth and the escalation at 14 days hands back to the owner instead of getting harsher.

## Limitations

Play Store reviews skew toward complaints about the app itself; the collection-related subset is a minority. Keyword classification (`--mode keyword`) is available for a quick offline pass but under-counts reasons stated indirectly; the LLM run is the one to report.
