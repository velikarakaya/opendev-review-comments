#!/usr/bin/env python3
"""One simple figure per hypothesis: the share of reports with several comments, by group.

"Several" here is 2 or more comments (more than once, as Veli first put it). Groups are the two
sides of a yes/no question, or quarters of the reports for a number (size, waiting time).
Writes figures/h1.png ... figures/h8.png (no H5: it is read by hand).
Run from the repository root: .venv/bin/python scripts/plot_hypotheses.py
"""
import textwrap
from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd

from analyse import COUNT, load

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


def bars(axis, names, parts, color=BLUE, offset=0.0, width=0.62, count=COUNT):
    """One bar per group: the share with 2+ comments, its median and its number of reports."""
    positions = np.arange(len(names)) + offset
    drawn = axis.bar(positions, [(p[count] >= 2).mean() for p in parts], width=width, color=color)
    labels = [f"{(p[count] >= 2).mean():.0%}\nmedian {p[count].median():g}\n{len(p):,} reports" for p in parts]
    axis.bar_label(drawn, labels, padding=5, color=INK, fontsize=12.5, linespacing=1.15)
    return positions


def style(axis, names, title, xlabel=None):
    axis.set_xticks(range(len(names)), names, fontsize=13, color=INK)
    axis.set_ylim(0, 1.15)
    axis.yaxis.set_visible(False)
    axis.spines[["top", "right", "left"]].set_visible(False)
    axis.spines["bottom"].set_color("#cccccc")
    axis.tick_params(axis="x", length=0)
    axis.set_title(title, loc="left", fontsize=15, color=INK, pad=12)
    if xlabel:
        axis.set_xlabel(xlabel, color=MUTED, fontsize=12.5, labelpad=8)


def yes_no(axis, d, column, yes, no, title):
    bars(axis, [yes, no], [d[d[column]], d[~d[column]]])
    style(axis, [yes, no], title)


def by_quarter(axis, d, column, title, xlabel):
    group, names = quarters(d[column])
    bars(axis, names, [d[group == i] for i in range(len(names))])
    style(axis, names, title, xlabel)


def save(figure, name, note):
    # Wrap the note to the figure's width (about 11 characters per inch at this size).
    width = int(figure.get_figwidth() * 11)
    note = textwrap.fill(note, width)
    lines = note.count("\n") + 1
    figure.text(0.01, 0.015, note, color=MUTED, fontsize=11.5)
    figure.tight_layout(rect=(0, 0.04 + 0.035 * lines, 1, 1), w_pad=3)
    figure.savefig(OUT / name, dpi=150, facecolor="white")
    plt.close(figure)


NOTE = "Bars: share of reports with 2 or more reviewer comments (more than once); below it, the median."


def main():
    d = load()
    OUT.mkdir(exist_ok=True)

    figure, (left, right) = plt.subplots(1, 2, figsize=(13, 5.6))
    by_quarter(left, d, "lines_first", "H1: by lines changed", "lines changed (quarters of reports)")
    by_quarter(right, d, "files_first", "H1: by files changed", "files changed (quarters of reports)")
    save(figure, "h1.png", NOTE + " First patch set.")

    # H2: comments per changed line, very small (lowest quarter) against medium (middle half).
    s = d[d.lines_first > 0]
    q1, q3 = s.lines_first.quantile([0.25, 0.75])
    small, medium = s[s.lines_first <= q1], s[(s.lines_first > q1) & (s.lines_first <= q3)]
    figure, (left, right) = plt.subplots(1, 2, figsize=(13, 5.6))
    names = [f"very small\n(1–{int(q1)} lines)", f"medium\n({int(q1) + 1}–{int(q3)} lines)"]
    density = [(p[COUNT] / p.lines_first).mean() for p in (small, medium)]
    drawn = left.bar(names, density, width=0.62, color=BLUE)
    left.bar_label(drawn, [f"{v:.2f}" for v in density], padding=5, color=INK, fontsize=12.5)
    style(left, names, "H2: comments per changed line (average)")
    left.set_ylim(0, max(density) * 1.25)
    bars(right, names, [small, medium])
    style(right, names, "H2: share with 2 or more comments")
    save(figure, "h2.png", "Left: review comments divided by lines changed. Right: " + NOTE[6:])

    code = d[~d.no_code_first]
    figure, (left, right) = plt.subplots(1, 2, figsize=(13, 5.6))
    yes_no(left, code.assign(no_test=~code.has_test_first), "no_test", "no test file", "with a test file",
           "H3a: test files (code changes only)")
    yes_no(right, d, "short_no_rationale", "short message,\nno bug link", "other messages",
           "H3b: commit message (exploratory)")
    save(figure, "h3.png", NOTE)

    h4 = d[d.files > 0]
    groups = [("no core file", h4[h4.core_share == 0]), ("some core files", h4[(h4.core_share > 0) & (h4.core_share < 1)]),
              ("only core files", h4[h4.core_share == 1])]
    figure, axis = plt.subplots(figsize=(9, 5.6))
    bars(axis, [g for g, _ in groups], [p for _, p in groups])
    style(axis, [g for g, _ in groups], "H4: share of the report's code files that are core files")
    projects = pd.read_csv("data/november/core_files.csv").project.nunique()  # those with 20+ reports
    save(figure, "h4.png", NOTE + f" {projects} largest projects.")

    figure, axis = plt.subplots(figsize=(9, 5.6))
    yes_no(axis, d, "newcomer_project", "newcomer\n(<3 earlier changes)", "other authors", "H6: author's experience in the project")
    save(figure, "h6.png", NOTE)

    # H7: review comments, and the same counting "recheck" and other CI commands, side by side.
    figure, axis = plt.subplots(figsize=(11, 6))
    names = ["Zuul CI failed\nat least once", "never failed"]
    parts = [d[d.zuul_failed_any], d[~d.zuul_failed_any]]
    bars(axis, names, parts, BLUE, -0.2, 0.38)
    bars(axis, names, parts, ORANGE, 0.2, 0.38, count="comments_with_ci")
    style(axis, names, "H7: CI failure")
    axis.set_ylim(0, 1.3)
    axis.legend(axis.containers[:2], ["review comments", "also counting “recheck” and other CI commands"],
                frameon=False, fontsize=12.5, loc="upper right", ncols=2)
    save(figure, "h7.png", NOTE)

    r = d[d.hours_to_first_review.notna()]
    figure, axis = plt.subplots(figsize=(10, 5.6))
    by_quarter(axis, r, "hours_to_first_review",
               "H8: wait for the first human review (exploratory)", "hours from ready for review (quarters of reports)")
    save(figure, "h8.png", NOTE + " Reports that got a first review from a person.")
    # Exploratory, added after the first results (2026-12-19).
    figure, (left, right) = plt.subplots(1, 2, figsize=(13, 5.6))
    by_quarter(left, d, "added_first", "E1: by lines added", "lines added (quarters of reports)")
    by_quarter(right, d, "deleted_first", "E1: by lines deleted", "lines deleted (quarters of reports)")
    save(figure, "e1.png", NOTE + " First patch set. Exploratory.")

    figure, axis = plt.subplots(figsize=(9, 5.6))
    yes_no(axis, d.assign(spec=d.project.str.endswith("-specs")), "spec", "design spec project\n(*-specs)",
           "other projects", "E2: design specifications (exploratory)")
    save(figure, "e2.png", NOTE)
    print("Saved figures/h1.png ... h8.png, e1.png, e2.png")


if __name__ == "__main__":
    main()
