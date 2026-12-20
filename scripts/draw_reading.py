#!/usr/bin/env python3
"""Draw the 40 reports to read by hand (exploratory, see docs/reading_codebook.md).

Top 20: the 20 reports with the most review comments. Comparison 20: drawn at random (seed 2026)
from reports with 2-10 review comments. Veli read 30 of these 40 (data/november/reading_by_veli.csv,
shuffled order, seed 2026, without the group); the 10 unread were removed. Writes the full
discussion of each read report (every item, all kinds, as in discussions.json.gz) to
data/november/reading_discussions.json.gz, one record per report with its group added.
Run from the repository root: python3 scripts/draw_reading.py
"""
import csv
import gzip
import io
import json
import random
from pathlib import Path

DATA = Path("data/november")
SEED = 2026


def main():
    reports = json.load(gzip.open(DATA / "discussions.json.gz", "rt", encoding="utf-8"))
    ranked = sorted(reports, key=lambda r: (-r["comment_count"], r["change"]))
    top = ranked[:20]
    assert ranked[19]["comment_count"] > ranked[20]["comment_count"], "tie at rank 20"
    pool = sorted((r for r in reports if 2 <= r["comment_count"] <= 10), key=lambda r: r["change"])
    compare = random.Random(SEED).sample(pool, 20)

    read = {int(r["change"]) for r in csv.DictReader(open(DATA / "reading_by_veli.csv", encoding="utf-8"))}
    drawn = [dict(r, group=group) for group, rs in (("top", top), ("compare", compare)) for r in rs]
    assert read <= {r["change"] for r in drawn}, "a labelled report was not drawn"
    chosen = [r for r in drawn if r["change"] in read]
    # mtime=0 keeps the file byte-identical between runs.
    with gzip.GzipFile(DATA / "reading_discussions.json.gz", "wb", mtime=0) as raw, \
            io.TextIOWrapper(raw, encoding="utf-8") as handle:
        json.dump(chosen, handle, ensure_ascii=False, indent=1)
    items = sum(len(r["comments"]) for r in chosen)
    n_top = sum(r["group"] == "top" for r in chosen)
    print(f"{len(drawn)} drawn, {len(chosen)} read ({n_top} top, {len(chosen) - n_top} compare), "
          f"{items} discussion items")


if __name__ == "__main__":
    main()
