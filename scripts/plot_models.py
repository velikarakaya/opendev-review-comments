#!/usr/bin/env python3
"""The hurdle model's estimates with 95% CIs: the main model and the H7 control side by side.

Left: odds ratio of getting any review comment. Right: rate ratio of how many, once there is
one. The H7 control adds log(1 + patch sets) and log(1 + days open) to the main model (as in
sensitivity.py); both are partly caused by the comments, so it tests an explanation, not an
effect. Both models are fitted here by analyse.hurdle, so their CIs are computed the same way.
Writes figures/models.png.
Run from the repository root: PYTHONPATH=scripts .venv/bin/python scripts/plot_models.py
"""
from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd

from analyse import COUNT, MODEL, hurdle, load

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

OUT = Path("figures")
BLUE, ORANGE, INK, MUTED, GRID = "#257de0", "#f47230", "#191919", "#666666", "#cccccc"
LABELS = {
    "log_lines": "Lines changed (per log unit)",
    "log_files": "Files changed (per log unit)",
    "has_test_first": "Adds or changes a test file",
    "no_code_first": "No code file",
    "short_no_rationale": "Short message, no bug link",
    "newcomer_project": "Author new to the project",
    "zuul_failed_any": "CI failed at least once",
    "branch_main": "Main branch",
}
PARTS = [("any comment (logit)", "Gets any review comment (odds ratio)"),
         ("how many (truncated NB)", "How many, once there is one (rate ratio)")]


def fits(d):
    held = d.assign(log_patch_sets=np.log1p(d.patch_sets), log_days_open=np.log1p(d.days_open))
    main = hurdle(d, COUNT, MODEL).assign(model="Main model")
    control = hurdle(held, COUNT, MODEL + ["log_patch_sets", "log_days_open"]).assign(
        model="H7 control: patch sets and time open held fixed")
    return pd.concat([main, control])


def check(t):
    """The refitted estimates must match the published tables."""
    published = pd.read_csv("results/models.csv").query("group == 'primary' and model == 'main'")
    mine = t[t.model == "Main model"].merge(published, on=["part", "term"])
    assert np.allclose(mine.estimate_x, mine.estimate_y) and np.allclose(mine.low_x, mine.low_y)
    sens = pd.read_csv("results/sensitivity.csv").query("decision == 'H7 control'")
    ctl = t[t.model != "Main model"].assign(test=lambda x: x.term + " (" + x.part + ")")
    joined = ctl.merge(sens, on="test")
    assert len(joined) == 2 * len(MODEL) and np.allclose(joined.estimate_x, joined.estimate_y)


def main():
    t = fits(load())
    check(t)
    t = t[t.term.isin(MODEL)]
    order = list(LABELS)[::-1]
    figure, axes = plt.subplots(1, 2, figsize=(13, 5.6), sharey=True)
    styles = [("Main model", BLUE, "o", 0.17), (t.model.unique()[1], ORANGE, "s", -0.17)]
    for axis, (part, title) in zip(axes, PARTS):
        for model, color, marker, shift in styles:
            s = t[(t.part == part) & (t.model == model)].set_index("term").loc[order]
            y = np.arange(len(order)) + shift
            axis.hlines(y, s.low, s.high, color=color, linewidth=2)
            axis.plot(s.estimate, y, marker, color=color, markersize=8,
                      markeredgecolor="white", markeredgewidth=1.5, label=model)
        axis.axvline(1, color=MUTED, linewidth=1, linestyle="--")
        axis.set_xscale("log")
        ticks = [0.25, 0.5, 1, 2, 4, 8]
        axis.set_xticks(ticks, [f"{x:g}" for x in ticks])
        axis.set_xlim(0.2, 10)
        axis.minorticks_off()
        axis.grid(axis="x", color="#eeeeee")
        axis.set_axisbelow(True)
        axis.spines[["top", "right", "left"]].set_visible(False)
        axis.spines["bottom"].set_color(GRID)
        axis.tick_params(axis="y", length=0, labelsize=12.5, labelcolor=INK)
        axis.tick_params(axis="x", labelsize=11.5, labelcolor=MUTED)
        axis.set_title(title, loc="left", fontsize=14, color=INK, pad=10)
        axis.text(1.07, len(order) - 0.45, "more →", color=MUTED, fontsize=11)
        axis.text(0.93, len(order) - 0.45, "← fewer", color=MUTED, fontsize=11, ha="right")
    axes[0].set_yticks(range(len(order)), [LABELS[o] for o in order])
    axes[0].set_ylim(-0.6, len(order) - 0.1)
    handles, labels = axes[0].get_legend_handles_labels()
    figure.legend(handles, labels, loc="upper center", ncol=2, frameon=False, fontsize=12.5,
                  bbox_to_anchor=(0.5, 1.0))
    figure.text(0.01, 0.015, "Points: estimates; lines: 95% confidence intervals (standard errors "
                "clustered by project); log scale, 1 = no association.\n4,202 reports; "
                "how many: the 2,088 reports with 1 or more comments.", color=MUTED, fontsize=11)
    figure.tight_layout(rect=(0, 0.08, 1, 0.94), w_pad=3)
    figure.savefig(OUT / "models.png", dpi=150, facecolor="white")
    plt.close(figure)
    print(t.pivot_table(index="term", columns=["part", "model"], values="estimate").round(2))


if __name__ == "__main__":
    main()
