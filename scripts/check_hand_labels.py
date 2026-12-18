#!/usr/bin/env python3
"""Compare the hand labels in data/november/hand_checks.json with the rules.

Prints, for each check: bot accounts, variables, H3b (both definitions) and H4. For H3b,
hand label N ("neither") means "lacks rationale"; rows labelled "?" are left out.
Ranges are 95%: Wilson for proportions, a bootstrap (fixed seed) for kappa.
"""
import csv
import json
import math
import random
from pathlib import Path

DATA = Path("data/november")
SEED = 20261222
KAPPA_NEEDED = 0.6  # DECISIONS.md, "H3b definitions"


def wilson(hits, n, z=1.96):
    if n == 0:
        return float("nan"), float("nan")
    p = hits / n
    centre = (p + z * z / (2 * n)) / (1 + z * z / n)
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return centre - half, centre + half


def kappa(pairs):
    n = len(pairs)
    observed = sum(a == b for a, b in pairs) / n
    rule = sum(a for a, _ in pairs) / n
    hand = sum(b for _, b in pairs) / n
    chance = rule * hand + (1 - rule) * (1 - hand)
    return 1.0 if chance == 1 else (observed - chance) / (1 - chance)


def kappa_range(pairs, draws=5000):
    rng = random.Random(SEED)
    values = sorted(kappa([rng.choice(pairs) for _ in pairs]) for _ in range(draws))
    return values[int(0.025 * draws)], values[int(0.975 * draws) - 1]


def read_csv(name):
    with (DATA / name).open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def main():
    labels = json.loads((DATA / "hand_checks.json").read_text(encoding="utf-8"))

    print("== Bot accounts")
    for row in read_csv("bot_accounts_check.csv"):
        got = labels.get("bot_accounts", {}).get(row["account_id"], {})
        print(f"  {row['account_id']:>6} {row['name'][:24]:24} hand={got.get('label', '-')} "
              f"bot={row['bot_comments']} human={row['human_comments']} {got.get('note', '')}")

    for key, name in (("variables", "Variables"), ("h4", "H4 core files")):
        print(f"\n== {name}")
        for change, got in sorted(labels.get(key, {}).items()):
            print(f"  {change} {got['label']} {got['note']}")

    print("\n== H3b: rule against hand label (N = lacks rationale)")
    variables = {r["change"]: r for r in read_csv("variables.csv")}
    hand = labels.get("h3b", {})
    sample = [r["change"] for r in read_csv("h3b_sample_50.csv")]
    usable = [c for c in sample if hand.get(c, {}).get("label") in ("Y", "L", "N")]
    print(f"  {len(usable)} of {len(sample)} messages usable "
          f"({len(sample) - len(usable)} unlabelled or '?')")
    for column in ("short_no_rationale", "subject_only_no_link"):
        pairs = [(variables[c][column] == "True", hand[c]["label"] == "N") for c in usable]
        tp = sum(r and h for r, h in pairs)
        flagged = sum(r for r, _ in pairs)
        truly = sum(h for _, h in pairs)
        k = kappa(pairs)
        low, high = kappa_range(pairs)
        p_low, p_high = wilson(tp, flagged)
        r_low, r_high = wilson(tp, truly)
        verdict = "meets 0.6" if k >= KAPPA_NEEDED else "below 0.6: exploratory"
        print(f"\n  {column}")
        print(f"    rule flags {flagged}, hand says N for {truly}, both {tp}")
        print(f"    precision {tp}/{flagged} = {tp / flagged:.2f} ({p_low:.2f}-{p_high:.2f})"
              if flagged else "    precision: nothing flagged")
        print(f"    recall    {tp}/{truly} = {tp / truly:.2f} ({r_low:.2f}-{r_high:.2f})"
              if truly else "    recall: no N labels")
        print(f"    kappa     {k:.2f} ({low:.2f}-{high:.2f})  -> {verdict}")
        for c in usable:
            rule, is_n = variables[c][column] == "True", hand[c]["label"] == "N"
            if rule != is_n:
                print(f"      disagree: {c} rule={'flag' if rule else 'no'} "
                      f"hand={hand[c]['label']} words={variables[c]['message_words']} "
                      f"{hand[c]['note']}")

    print("\n  Bug-link check: hand L should have bug_link = True")
    for c in usable:
        if hand[c]["label"] == "L" and variables[c]["bug_link"] != "True":
            print(f"    L but no bug_link: {c} {hand[c]['note']}")
    print("    done")


if __name__ == "__main__":
    main()
