#!/usr/bin/env python3
"""Draw 50 random first-patch-set commit messages for the H3b hand check.

Writes data/november/h3b_sample_50.csv. It does not show what the H3b rule says about each
message, so the hand labels are blind; the rule is compared with them afterwards.
"""
import csv
import json
import random
from pathlib import Path

from comment_rules import BASE, redact

SEED = 20261219
CHANGES = Path("data/november/changes.csv")
REVISIONS = Path("data/raw/november/revisions")
OUT = Path("data/november/h3b_sample_50.csv")


def main():
    with CHANGES.open(newline="", encoding="utf-8") as handle:
        primary = [r for r in csv.DictReader(handle) if not r["excluded"]]
    primary.sort(key=lambda r: int(r["change"]))
    rows = []
    for change in random.Random(SEED).sample(primary, 50):
        number = change["change"]
        first = json.loads((REVISIONS / f"{number}.json").read_text(encoding="utf-8"))[0]
        rows.append({
            "change": number,
            "url": f"{BASE}/c/{change['project']}/+/{number}/1//COMMIT_MSG",
            "project": change["project"],
            "message": redact(first["message"]).strip(),
        })
    with OUT.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print(f"{len(rows)} messages: {OUT}")


if __name__ == "__main__":
    main()
