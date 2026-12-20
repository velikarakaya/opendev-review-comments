#!/usr/bin/env python3
"""Agreement between Claude's codes and Veli's blind labels on the 20% check (tabs 9 and 10).

Reads data/november/hand_checks.json (labels saved by label_server.py) and
data/november/reading_codes.csv; prints Cohen's kappa with a bootstrap range for the topic and
for each yes/no content code, and writes results/reading_agreement.csv.
Run from the repository root: python3 scripts/reading_agreement.py
"""
import csv
import json
import random
from collections import Counter
from pathlib import Path

DATA, OUT = Path("data/november"), Path("results")
SEED = 2026


def kappa(pairs):
    """Cohen's kappa for any number of categories (yes/no included)."""
    n = len(pairs)
    observed = sum(a == b for a, b in pairs) / n
    first, second = Counter(a for a, _ in pairs), Counter(b for _, b in pairs)
    chance = sum(first[k] * second[k] for k in first) / n ** 2
    return 1.0 if chance == 1 else (observed - chance) / (1 - chance)


def kappa_range(pairs, draws=5000):
    rng = random.Random(SEED)
    values = sorted(kappa([rng.choice(pairs) for _ in pairs]) for _ in range(draws))
    return values[int(0.025 * draws)], values[int(0.975 * draws) - 1]


def content_flags(label, note):
    if label == "N":
        return set()
    if label == "M":
        return {c for c in "TWC" if c in note.upper()}
    return {label}


def main():
    saved = json.loads((DATA / "hand_checks.json").read_text(encoding="utf-8"))
    topic_labels = saved.get("reading_topic", {})
    content_labels = saved.get("reading_content", {})
    codes = {r["comment"]: r for r in csv.DictReader((DATA / "reading_codes.csv").open(encoding="utf-8"))}
    check = [r["comment"] for r in csv.DictReader((DATA / "reading_check.csv").open(encoding="utf-8"))]

    rows = []
    topic_pairs = [(codes[c]["topic"], topic_labels[c]["label"]) for c in check
                   if c in topic_labels and topic_labels[c]["label"] != "?"]
    rows.append(result("topic", topic_pairs))
    labelled = [c for c in check if c in content_labels]
    for flag, column in (("T", "asks_tests"), ("W", "asks_why"), ("C", "mentions_ci")):
        pairs = [(codes[c][column] == "1",
                  flag in content_flags(content_labels[c]["label"], content_labels[c].get("note", "")))
                 for c in labelled]
        rows.append(result(column, pairs))
    with (OUT / "reading_agreement.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print(f"{len(topic_pairs)} of {len(check)} topic labels, {len(labelled)} content labels")
    for r in rows:
        print(r)


def result(name, pairs):
    if not pairs:
        return {"code": name, "pairs": 0, "agreement": None, "kappa": None, "kappa_low": None, "kappa_high": None}
    low, high = kappa_range(pairs)
    return {"code": name, "pairs": len(pairs),
            "agreement": round(sum(a == b for a, b in pairs) / len(pairs), 3),
            "kappa": round(kappa(pairs), 3), "kappa_low": round(low, 3), "kappa_high": round(high, 3)}


if __name__ == "__main__":
    main()
