from __future__ import annotations

import json
from pathlib import Path

from google_play_scraper import Sort, reviews

APPS = {"khatabook": "com.khatabook", "vyapar": "in.android.vyapar", "okcredit": "app.okcredit.merchant"}
PER_APP = 400


def main() -> None:
    out = Path("research/data/reviews.jsonl")
    with out.open("w") as f:
        for name, pkg in APPS.items():
            rows, _ = reviews(pkg, lang="en", country="in", sort=Sort.NEWEST, count=PER_APP)
            for r in rows:
                f.write(json.dumps({"app": name, "score": r["score"], "text": r["content"], "at": str(r["at"])}) + "\n")
            print(f"{name}: {len(rows)} reviews")
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
