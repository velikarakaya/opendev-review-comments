#!/usr/bin/env python3
"""Draw the reports and comments to read by hand (exploratory, see docs/reading_codebook.md).

Top 20: the 20 reports with the most review comments. Comparison 20: drawn at random (seed 2026)
from reports with 2-10 review comments. Every counted review comment on those 40 reports is
written to data/november/reading_comments.csv; a random 20% of them (seed 2026), without codes,
to data/november/reading_check.csv for the blind check on the labelling page.
Run from the repository root: python3 scripts/draw_reading.py
"""
import csv
import gzip
import json
import random
from pathlib import Path

DATA = Path("data/november")
SEED = 2026
COUNTED = {"human_review", "ai_review"}


def main():
    reports = json.load(gzip.open(DATA / "discussions.json.gz", "rt", encoding="utf-8"))
    ranked = sorted(reports, key=lambda r: (-r["comment_count"], r["change"]))
    top = ranked[:20]
    assert ranked[19]["comment_count"] > ranked[20]["comment_count"], "tie at rank 20"
    pool = sorted((r for r in reports if 2 <= r["comment_count"] <= 10), key=lambda r: r["change"])
    compare = random.Random(SEED).sample(pool, 20)

    rows = []
    for group, chosen in (("top", top), ("compare", compare)):
        for r in chosen:
            for c in r["comments"]:
                if c["comment_kind"] in COUNTED:
                    rows.append({"group": group, "change": r["change"], "project": r["project"],
                                 "report_comments": r["comment_count"], "comment": c["id"],
                                 "url": c["url"], "kind": c["comment_kind"], "where": c["file"] or c["kind"],
                                 "date": c["date"], "text": c["text"]})
    fields = list(rows[0])
    with (DATA / "reading_comments.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fields)
        writer.writeheader()
        writer.writerows(rows)

    check = random.Random(SEED).sample(rows, round(0.2 * len(rows)))
    check.sort(key=lambda r: (r["change"], r["date"]))
    with (DATA / "reading_check.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, ["comment", "change", "project", "where", "url", "text"],
                                extrasaction="ignore")
        writer.writeheader()
        writer.writerows(check)
    print(f"{len(rows)} comments on {len(top) + len(compare)} reports "
          f"({sum(r['group'] == 'top' for r in rows)} top, {sum(r['group'] == 'compare' for r in rows)} compare); "
          f"{len(check)} for the blind check")


if __name__ == "__main__":
    main()
