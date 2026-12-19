#!/usr/bin/env python3
"""One simple figure per hypothesis: the share of reports with several comments, by group.

"Several" here is 2 or more comments (more than the median report). Groups are the two
sides of a yes/no question, or quarters of the reports for a number (size, waiting time).
Writes figures/h1.png ... figures/h8.png (no H5: it is read by hand).
Run from the repository root: .venv/bin/python scripts/plot_hypotheses.py
"""
from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd

from analyse import COUNT, load, several_cutoffs

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

OUT = Path("figures")
BLUE, ORANGE, INK, MUTED = "#257de0", "#f47230", "#191919", "#666666"


def quarters(x):
    """Group a number by its quartiles. Tied quartiles are merged, so a group is never empty."""
    cuts = sorted(set(x.quantile([0.25, 0.5, 0.75])))
    group = np.searchsorted(cuts, x, side="left")  # 0: <= first cut, 1: <= second, ...
    edges = [x.min()] + cuts
    whole = (x == x.round()).all()  # counts: "8–32"; hours: "over 7.5–32"
    num = lambda v: f"{round(v, 1):g}"  # labels only: hours to one decimal
    low = (lambda a: num(a + 1)) if whole else (lambda a: f"over {num(a)}")
    span = lambda a, b: a if a == num(b) else f"{a}–{num(b)}"  # "2" rather than "2–2"
    names = [span(num(edges[0]), cuts[0])] + [span(low(a), b) for a, b in zip(cuts, cuts[1:])]
    names.append(f"{num(cuts[-1] + 1)} or more" if whole else f"over {num(cuts[-1])}")
    return group, names


def bars(axis, names, shares, ns, color=BLUE, offset=0.0, width=0.62):
    positions = np.arange(len(names)) + offset
    drawn = axis.bar(positions, shares, width=width, color=color)
    axis.bar_label(drawn, [f"{s:.0%}\n({n:,} reports)" for s, n in zip(shares, ns)],
                   padding=4, color=INK, fontsize=9.5)
    return positions


def style(axis, names, title, xlabel=None):
    axis.set_xticks(range(len(names)), names, fontsize=10, color=INK)
    axis.set_ylim(0, 1)
    axis.yaxis.set_visible(False)
    axis.spines[["top", "right", "left"]].set_visible(False)
    axis.spines["bottom"].set_color("#cccccc")
    axis.tick_params(axis="x", length=0)
    axis.set_title(title, loc="left", fontsize=11.5, color=INK, pad=10)
    if xlabel:
        axis.set_xlabel(xlabel, color=MUTED, fontsize=10, labelpad=6)


def several(s):
    return (s[COUNT] >= 2).mean()


def yes_no(axis, d, column, yes, no, title):
    groups = [(yes, d[d[column]]), (no, d[~d[column]])]
    bars(axis, [g for g, _ in groups], [several(s) for _, s in groups], [len(s) for _, s in groups])
    style(axis, [g for g, _ in groups], title)


def by_quarter(axis, d, column, title, xlabel):
    group, names = quarters(d[column])
    parts = [d[group == i] for i in range(len(names))]
    bars(axis, names, [several(s) for s in parts], [len(s) for s in parts])
    style(axis, names, title, xlabel)


def save(figure, name, note):
    figure.text(0.01, 0.01, note, color=MUTED, fontsize=9)
    figure.tight_layout(rect=(0, 0.06, 1, 1))
    figure.savefig(OUT / name, dpi=150, facecolor="white")
    plt.close(figure)


NOTE = "Bars: share of reports with 2 or more review comments (more than the median report)."


def main():
    d = load()
    assert dict(several_cutoffs(d[COUNT]))["above the median"] == 2
    OUT.mkdir(exist_ok=True)

    figure, (left, right) = plt.subplots(1, 2, figsize=(11, 4.2))
    by_quarter(left, d, "lines_first", "H1: by lines changed", "lines changed (quarters of reports)")
    by_quarter(right, d, "files_first", "H1: by files changed", "files changed (quarters of reports)")
    save(figure, "h1.png", NOTE + " First patch set.")

    # H2: comments per changed line, very small (lowest quarter) against medium (middle half).
    s = d[d.lines_first > 0]
    q1, q3 = s.lines_first.quantile([0.25, 0.75])
    small, medium = s[s.lines_first <= q1], s[(s.lines_first > q1) & (s.lines_first <= q3)]
    figure, (left, right) = plt.subplots(1, 2, figsize=(11, 4.2))
    names = [f"very small\n(1–{int(q1)} lines)", f"medium\n({int(q1) + 1}–{int(q3)} lines)"]
    density = [(p[COUNT] / p.lines_first).mean() for p in (small, medium)]
    drawn = left.bar(names, density, width=0.62, color=BLUE)
    left.bar_label(drawn, [f"{v:.2f}" for v in density], padding=4, color=INK, fontsize=10)
    left.set_ylim(0, max(density) * 1.25)
    style(left, names, "H2: comments per changed line (average)")
    left.set_ylim(0, max(density) * 1.25)
    bars(right, names, [several(p) for p in (small, medium)], [len(p) for p in (small, medium)])
    style(right, names, "H2: share with 2 or more comments")
    save(figure, "h2.png", "Left: review comments divided by lines changed. Right: " + NOTE[6:])

    code = d[~d.no_code_first]
    figure, (left, right) = plt.subplots(1, 2, figsize=(11, 4.2))
    yes_no(left, code.assign(no_test=~code.has_test_first), "no_test", "no test file", "with a test file",
           "H3a: test files (code changes only)")
    yes_no(right, d, "short_no_rationale", "short message,\nno bug link", "other messages",
           "H3b: commit message (exploratory)")
    save(figure, "h3.png", NOTE)

    h4 = d[d.files > 0]
    groups = [("no core file", h4[h4.core_share == 0]), ("some core files", h4[(h4.core_share > 0) & (h4.core_share < 1)]),
              ("only core files", h4[h4.core_share == 1])]
    figure, axis = plt.subplots(figsize=(7.5, 4.2))
    bars(axis, [g for g, _ in groups], [several(p) for _, p in groups], [len(p) for _, p in groups])
    style(axis, [g for g, _ in groups], "H4: share of the report's code files that are core files")
    projects = pd.read_csv("data/november/core_files.csv").project.nunique()  # those with 20+ reports
    save(figure, "h4.png", NOTE + f" {projects} largest projects.")

    figure, axis = plt.subplots(figsize=(7.5, 4.2))
    yes_no(axis, d, "newcomer_project", "newcomer\n(<3 earlier changes)", "other authors", "H6: author's experience in the project")
    save(figure, "h6.png", NOTE)

    # H7: with and without "recheck", side by side.
    figure, axis = plt.subplots(figsize=(8.5, 4.4))
    names = ["Zuul CI failed\nat least once", "never failed"]
    parts = [d[d.zuul_failed_any], d[~d.zuul_failed_any]]
    bars(axis, names, [several(p) for p in parts], [len(p) for p in parts], BLUE, -0.2, 0.38)
    without = [(p.comments_no_ci >= 2).mean() for p in parts]
    drawn = axis.bar(np.arange(2) + 0.2, without, width=0.38, color=ORANGE)
    axis.bar_label(drawn, [f"{v:.0%}" for v in without], padding=4, color=INK, fontsize=9.5)
    style(axis, names, "H7: CI failure")
    axis.legend([axis.containers[0], drawn], ["all review comments", "without “recheck” and other CI commands"],
                frameon=False, fontsize=9.5, loc="upper right")
    save(figure, "h7.png", NOTE)

    r = d[d.hours_to_first_review.notna()]
    figure, axis = plt.subplots(figsize=(8.5, 4.2))
    by_quarter(axis, r, "hours_to_first_review",
               "H8: wait for the first human review (exploratory)", "hours from ready for review (quarters of reports)")
    save(figure, "h8.png", NOTE + " Reports that got a first review from a person.")
    print("Saved figures/h1.png ... h8.png")


if __name__ == "__main__":
    main()
