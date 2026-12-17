#!/usr/bin/env python3
"""Plot how many comments each change received, in all and from humans. Needs matplotlib.

Reads data/november/changes.csv and writes figures/comment_distribution.png.
"""
import argparse
import csv
from pathlib import Path
from statistics import mean, median

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

BINS = [(0, 0), (1, 1), (2, 2), (3, 3), (4, 4), (5, 5), (6, None)]
TOTAL_BINS = [(0, 0), (1, 2), (3, 5), (6, 10), (11, 20), (21, 50), (51, 100), (101, None)]
THRESHOLDS = [2, 3, 4, 5, 6]  # readings of "several", see DECISIONS.md
BLUE, GRAY, INK, MUTED = "#257de0", "#8c8c8c", "#191919", "#666666"


def bin_name(low, high):
    if high is None:
        return f"{low}+"
    return str(low) if low == high else f"{low}–{high}"


def group(counts, bins=BINS):
    """Return the number of changes in each range."""
    return [sum(c >= low and (high is None or c <= high) for c in counts)
            for low, high in bins]


def percentile(sorted_counts, p):
    index = min(len(sorted_counts) - 1, int(round(p / 100 * (len(sorted_counts) - 1))))
    return sorted_counts[index]


def plot_total(counts, out):
    """Plot the unfiltered distribution of total comments across all closed changes."""
    ordered = sorted(counts)
    n = len(ordered)
    med, avg = median(ordered), mean(ordered)
    q25, q75, p90, p99 = (percentile(ordered, p) for p in (25, 75, 90, 99))

    figure, (left, right) = plt.subplots(
        1, 2, figsize=(12.6, 5.6), gridspec_kw={"width_ratios": [1.15, 1]})

    # Left: exact integer counts for 0..30 comments (the bulk of the distribution).
    cutoff = 30
    xs = list(range(cutoff + 1))
    ys = [counts.count(x) for x in xs]
    in_bulk = sum(ys)
    left.bar(xs, ys, width=0.82, color=BLUE, alpha=0.9)
    left.axvline(med, color=INK, linestyle="--", linewidth=1.3)
    left.axvline(avg, color="#b54708", linestyle=":", linewidth=1.5)
    top_y = max(ys)
    left.text(med + 0.5, top_y * 0.96, f"Median: {med:g}", color=INK, fontsize=10, va="top")
    left.text(avg + 0.5, top_y * 0.87, f"Mean: {avg:.1f}", color="#b54708", fontsize=10, va="top")
    left.set_title(
        f"Exact counts up to {cutoff} comments ({in_bulk:,} of {n:,} reports, {in_bulk / n:.1%})",
        loc="left", color=INK, fontsize=11.5, pad=10)
    left.set_xlabel("Comments per report", color=MUTED, fontsize=10.5, labelpad=6)
    left.set_ylabel("Number of reports", color=MUTED, fontsize=10.5, labelpad=8)
    left.set_xlim(-0.8, cutoff + 0.8)
    left.set_ylim(0, top_y * 1.12)
    left.spines[["top", "right"]].set_visible(False)
    left.spines[["left", "bottom"]].set_color("#cccccc")
    left.tick_params(colors=INK, labelsize=10)

    # Right: full range grouped to show the long tail up to the maximum.
    names = [bin_name(low, high) for low, high in TOTAL_BINS]
    values = group(counts, TOTAL_BINS)
    bars = right.barh(names, values, height=0.64, color=BLUE, alpha=0.9)
    shares = [v / n for v in values]
    right.bar_label(
        bars,
        [f"{v:,} ({'<1%' if 0 < s < 0.01 else f'{s:.1%}'})" for v, s in zip(values, shares)],
        padding=5, color=INK, fontsize=10)
    right.set_title(
        f"Full range across all {n:,} reports (max {max(ordered):,})",
        loc="left", color=INK, fontsize=11.5, pad=10)
    right.set_xlim(0, max(values) * 1.32)
    right.invert_yaxis()
    right.xaxis.set_visible(False)
    right.set_ylabel("Comment count range", color=MUTED, fontsize=10.5, labelpad=8)
    right.tick_params(axis="y", length=0, labelsize=10.5, labelcolor=INK)
    right.spines[["top", "right", "bottom"]].set_visible(False)
    right.spines["left"].set_color("#cccccc")

    figure.suptitle(
        "Distribution of code review comments per closed OpenDev report (November 2026)",
        x=0.02, ha="left", fontsize=15, color=INK)
    figure.text(0.02, 0.02, color=MUTED, fontsize=10, s=(
        f"All {n:,} reports closed on OpenDev in November 2026 (UTC): {sum(counts):,} total "
        f"comments (unfiltered, all inline and change-level comments combined).\n"
        f"Median {med:g} (IQR {q25}–{q75}), mean {avg:.1f}, 90th percentile {p90}, "
        f"99th percentile {p99}, maximum {max(ordered):,}."))
    figure.tight_layout(rect=(0.01, 0.09, 1, 0.94), w_pad=2.5)
    out.parent.mkdir(exist_ok=True)
    figure.savefig(out, dpi=160, facecolor="white")

    print(f"All {n:,} reports, {sum(counts):,} comments total "
          f"(median {med:g}, IQR {q25}-{q75}, mean {avg:.2f}, max {max(ordered):,})")
    for name, value, share in zip(names, values, shares):
        print(f"  {name:>7} {value:6,} ({share:5.1%})")
    print(f"Saved {out}")


def panel(axis, names, counts, color, title):
    values = group(counts)
    bars = axis.barh(names, values, height=0.62, color=color)
    shares = [v / len(counts) for v in values]
    axis.bar_label(bars, [f"{v:,} ({'<1%' if 0 < s < 0.01 else f'{s:.0%}'})"
                          for v, s in zip(values, shares)], padding=5, color=INK, fontsize=10)
    axis.set_title(f"{title}: {sum(counts):,}\nmedian {median(counts):g}, mean {mean(counts):.1f}, "
                   f"maximum {max(counts)}", loc="left", color=INK, fontsize=12, pad=10)
    axis.xaxis.set_visible(False)
    axis.tick_params(axis="y", length=0, labelsize=11, labelcolor=INK)
    axis.spines[["top", "right", "bottom"]].set_visible(False)
    axis.spines["left"].set_color("#cccccc")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=Path("data/november/changes.csv"))
    parser.add_argument("--all", action="store_true",
                        help="all changes, instead of the primary analysis (sensitivity)")
    parser.add_argument("--total", action="store_true",
                        help="unfiltered total comments across all closed reports (no split)")
    args = parser.parse_args()

    if args.total:
        with args.input.open(newline="", encoding="utf-8") as handle:
            counts = [int(r["all_comments"]) for r in csv.DictReader(handle)]
        plot_total(counts, Path("figures/comment_distribution_total.png"))
        return

    out = Path("figures/comment_distribution" + ("_all" if args.all else "") + ".png")

    with args.input.open(newline="", encoding="utf-8") as handle:
        rows = [r for r in csv.DictReader(handle) if args.all or not r["excluded"]]
    everything = [int(r["all_comments"]) for r in rows]
    human = [int(r["human_comments"]) for r in rows]
    names = [bin_name(low, high) for low, high in BINS]

    # Both panels share one scale, so their bars can be compared.
    figure, (left, right) = plt.subplots(1, 2, figsize=(12, 5.8), sharex=True, sharey=True)
    panel(left, names, everything, GRAY, "All comments")
    panel(right, names, human, BLUE, "Human comments")
    left.set_xlim(0, max(group(everything) + group(human)) * 1.25)
    left.invert_yaxis()
    left.set_ylabel("Comments on a change", color=MUTED, fontsize=11, labelpad=14)
    figure.suptitle("Nearly every change has comments, but more than half have none from a human reviewer",
                    x=0.02, ha="left", fontsize=16, color=INK)
    figure.text(0.02, 0.02, color=MUTED, fontsize=10, s=(
        f"Bars: number of changes, out of {len(rows):,} closed on OpenDev in November 2026 (UTC)"
        + (", all changes. " if args.all else ", without DNM changes and changes by bots or AI agents. ")
        + "Most comments\nare CI results from bots. Human comments leave out bots, the change's own author, "
        "CI commands such as \u201crecheck\u201d, and Done, Acknowledged, LGTM and Thanks."))
    figure.tight_layout(rect=(0.01, 0.09, 1, 0.97), w_pad=3)
    out.parent.mkdir(exist_ok=True)
    figure.savefig(out, dpi=160, facecolor="white")

    print(f"{'range':>6} {'all':>7} {'human':>7}  (changes)")
    for name, a, h in zip(names, group(everything), group(human)):
        print(f"{name:>6} {a:7,} {h:7,}")
    print("\nHuman comments, at least:")
    for t in THRESHOLDS:
        group_counts = [c for c in human if c >= t]
        print(f"{t:>6} {len(group_counts):7,} changes ({len(group_counts) / len(human):.1%}), "
              f"{sum(group_counts) / sum(human):.1%} of human comments")
    print(f"Saved {out}")


if __name__ == "__main__":
    main()
