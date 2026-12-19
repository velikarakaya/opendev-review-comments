#!/usr/bin/env python3
"""Plot how many review comments each report (change) received. Needs matplotlib.

Reads data/november/changes.csv and writes figures/comment_distribution.png. The count is
the `comments` column: every comment except CI build results (human review, automated
review and the author's replies).
"""
import argparse
import csv
from pathlib import Path
from statistics import mean, median

import matplotlib
import numpy as np

from analyse import gini, several_cutoffs, top_share
matplotlib.use("Agg")
import matplotlib.pyplot as plt

TOTAL_BINS = [(0, 0), (1, 2), (3, 5), (6, 10), (11, 20), (21, 50), (51, 100), (101, None)]
BLUE, GRAY, INK, MUTED = "#257de0", "#8c8c8c", "#191919", "#666666"


def bin_name(low, high):
    if high is None:
        return f"{low}+"
    return str(low) if low == high else f"{low}–{high}"


def group(counts, bins):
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


def plot_concentration(counts, cutoffs, out):
    """Left: Lorenz curve with the Gini. Right: share of reports with at least k comments
    (log-log), with the cut-offs of "several" marked."""
    x = np.sort(np.asarray(counts))
    n = len(x)
    figure, (left, right) = plt.subplots(1, 2, figsize=(13, 5.6))

    reports = np.arange(n + 1) / n * 100
    comments = np.concatenate([[0], np.cumsum(x)]) / x.sum() * 100
    left.plot([0, 100], [0, 100], color=GRAY, linestyle="--", linewidth=1.5)
    left.plot(reports, comments, color=BLUE, linewidth=2.5)
    left.text(3, 90, "dashed: every report gets\nthe same number of comments", color=MUTED, fontsize=12, va="top")
    share = top_share(x, 0.05)
    left.plot([95], [100 - share * 100], "o", color=INK, markersize=8)
    left.annotate(f"the top 5% of reports\nget {share:.0%} of all comments",
                  xy=(95, 100 - share * 100), xytext=(38, 25), fontsize=12.5, color=INK,
                  arrowprops={"arrowstyle": "->", "color": INK})
    left.set_title(f"How unequal: Gini {gini(x):.2f}", loc="left", fontsize=15, color=INK, pad=12)
    left.set_xlabel("% of reports (fewest comments first)", color=MUTED, fontsize=12.5)
    left.set_ylabel("% of all comments", color=MUTED, fontsize=12.5)
    left.set_xlim(0, 100)
    left.set_ylim(0, 100)

    ks = np.arange(1, x.max() + 1)
    at_least = [(x >= k).mean() * 100 for k in ks]
    right.loglog(ks, at_least, color=BLUE, linewidth=2.5)
    for label, k in cutoffs:
        y = (x >= k).mean() * 100
        right.plot([k], [y], "o", color=INK, markersize=7)
        right.annotate(f"{k}+: {y:.0f}%", xy=(k, y), xytext=(8, 4), textcoords="offset points",
                       fontsize=12, color=INK)
    right.set_title("The long tail (both axes on a log scale)", loc="left", fontsize=15, color=INK, pad=12)
    right.set_xlabel("at least this many comments", color=MUTED, fontsize=12.5)
    right.set_ylabel("% of reports", color=MUTED, fontsize=12.5)
    right.set_xticks([1, 2, 5, 10, 20, 50, 100, 200], ["1", "2", "5", "10", "20", "50", "100", "200"])
    right.set_yticks([0.1, 1, 10, 100], ["0.1", "1", "10", "100"])
    right.minorticks_off()

    for axis in (left, right):
        axis.spines[["top", "right"]].set_visible(False)
        axis.spines[["left", "bottom"]].set_color("#cccccc")
        axis.tick_params(colors=INK, labelsize=12)
    figure.text(0.01, 0.015, f"{n:,} reports, primary analysis. Dots on the right: the cut-offs of "
                "\"several\" (above the median, top quarter, top tenth, top 5%).", color=MUTED, fontsize=11.5)
    figure.tight_layout(rect=(0, 0.06, 1, 1), w_pad=4)
    figure.savefig(out, dpi=160, facecolor="white")
    plt.close(figure)
    print(f"Gini {gini(x):.2f}; top 5% get {share:.0%} of comments. Saved {out}")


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
    counts = [int(r["comments"]) for r in rows]
    # Groups: 0, 1, then split at the cut-offs of "several", taken from the primary reports.
    with args.input.open(newline="", encoding="utf-8") as handle:
        primary = [int(r["comments"]) for r in csv.DictReader(handle) if not r["excluded"]]
    cutoffs = several_cutoffs(primary)
    edges = [0, 1] + [k for _, k in cutoffs]
    bins = [(low, high - 1) for low, high in zip(edges, edges[1:])] + [(edges[-1], None)]
    names = [bin_name(low, high) for low, high in bins]
    values = group(counts, bins)

    figure, axis = plt.subplots(figsize=(10, 5.6))
    bars = axis.barh(names, values, height=0.64, color=BLUE)
    axis.bar_label(bars, [f"{v:,} ({v / len(counts):.0%})" for v in values],
                   padding=5, color=INK, fontsize=10.5)
    axis.invert_yaxis()
    axis.set_xlim(0, max(values) * 1.25)
    axis.xaxis.set_visible(False)
    axis.set_ylabel("Review comments on the report", color=MUTED, fontsize=11, labelpad=10)
    axis.tick_params(axis="y", length=0, labelsize=11, labelcolor=INK)
    axis.spines[["top", "right", "bottom"]].set_visible(False)
    axis.spines["left"].set_color("#cccccc")
    which = "all" if args.all else "primary analysis"
    axis.set_title(f"Review comments per report ({len(counts):,} reports, {which})",
                   loc="left", color=INK, fontsize=14, pad=12)
    figure.text(0.02, 0.02, color=MUTED, fontsize=10, s=(
        f"Reports closed on OpenDev in November 2026. {sum(counts):,} comments; median "
        f"{median(counts):g}, mean {mean(counts):.1f}, maximum {max(counts)}.\n"
        "Counted: comments by reviewers, review bots and the author. Not counted: CI build results.\n"
        "Groups from 2 on start above the median, the top quarter, the top tenth and the top 5% of reports."))
    figure.tight_layout(rect=(0.01, 0.11, 1, 1))
    out.parent.mkdir(exist_ok=True)
    figure.savefig(out, dpi=160, facecolor="white")

    if not args.all:
        plot_concentration(counts, cutoffs, Path("figures/comment_concentration.png"))
    for name, value in zip(names, values):
        print(f"{name:>6} {value:6,} ({value / len(counts):5.1%})")
    for label, k in cutoffs:
        print(f"{label}: {k}+ comments, {sum(c >= k for c in counts):,} reports")
    print(f"Saved {out}")


if __name__ == "__main__":
    main()
