#!/usr/bin/env python3
"""Draw 5 random primary changes from variables.csv for checking by hand against Gerrit.

Writes data/november/variables_check_5.csv; make_label_pages.py builds its page.
"""
import csv
import random
from pathlib import Path

from label_sample import BASE

SEED = 20261220
SOURCE = Path("data/november/variables.csv")
OUT = Path("data/november/variables_check_5.csv")


def main():
    with SOURCE.open(newline="", encoding="utf-8") as handle:
        rows = [r for r in csv.DictReader(handle) if not r["excluded"]]
    picked = random.Random(SEED).sample(rows, 5)
    for r in picked:
        r["url"] = f"{BASE}/c/{r['project']}/+/{r['change']}"
    columns = ["change", "url"] + [c for c in picked[0] if c not in ("change", "url")]
    with OUT.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns)
        writer.writeheader()
        writer.writerows(picked)
    print(f"5 changes: {OUT}")


if __name__ == "__main__":
    main()
