#!/usr/bin/env python3
"""Summarise the hand-coded comments of the 40 read reports (exploratory, docs/reading_codebook.md).

Reads data/november/reading_codes.csv (one code per review comment) with the report variables,
and writes results/reading_topics.csv (topic shares by group), results/reading_reports.csv (one
row per report: its most frequent topic and design share) and results/reading_content.csv (the
H3a, H3b and H7 content comparisons). Prints a summary.
Run from the repository root: python3 scripts/analyse_reading.py
"""
from pathlib import Path

import pandas as pd

DATA, OUT = Path("data/november"), Path("results")
TOPICS = ["D", "B", "T", "X", "S", "P", "A", "O"]  # table order; also the tie rule
NAMES = {"D": "design", "B": "correctness", "T": "tests", "X": "documentation and wording",
         "S": "style", "P": "process", "A": "acknowledgement only", "O": "other"}
SUBSTANTIVE = [t for t in TOPICS if t not in ("A", "O")]


def main_topic(topics):
    counts = topics[topics.isin(SUBSTANTIVE)].value_counts()
    if counts.empty:
        return ""
    best = counts.max()
    return next(t for t in SUBSTANTIVE if counts.get(t, 0) == best)


def main():
    codes = pd.read_csv(DATA / "reading_codes.csv")
    variables = pd.read_csv(DATA / "variables.csv")
    d = codes.merge(variables[["change", "project", "has_test_first", "no_code_first",
                               "short_no_rationale", "zuul_failed_any"]], on="change", how="left")
    assert d.project.notna().all()
    d["spec"] = d.project.str.endswith("-specs")

    # Topic shares by group, of all comments and of substantive ones (without A and O).
    rows = []
    for group, g in d.groupby("group"):
        sub = g[g.topic.isin(SUBSTANTIVE)]
        for t in TOPICS:
            rows.append({"group": group, "topic": t, "name": NAMES[t], "comments": int((g.topic == t).sum()),
                         "share_all": round((g.topic == t).mean(), 3),
                         "share_substantive": round((sub.topic == t).mean(), 3) if t in SUBSTANTIVE else None})
    topics = pd.DataFrame(rows)
    topics.to_csv(OUT / "reading_topics.csv", index=False)

    # One row per report.
    reports = d.groupby("change").agg(group=("group", "first"), project=("project", "first"),
                                      spec=("spec", "first"), comments=("topic", "size"),
                                      main_topic=("topic", main_topic),
                                      design_share=("topic", lambda t: round((t == "D").mean(), 3)))
    reports = reports.reset_index().sort_values(["group", "comments"], ascending=[False, False])
    reports.to_csv(OUT / "reading_reports.csv", index=False)

    # Content: H3a (code reports only), H3b, H7; per comment and per report.
    content = []
    for name, column, code, subset in (
            ("H3a: asks for tests", "has_test_first", "asks_tests", d.no_code_first == False),  # noqa: E712
            ("H3b: asks why", "short_no_rationale", "asks_why", slice(None)),
            ("H7: mentions CI", "zuul_failed_any", "mentions_ci", slice(None))):
        s = d[subset]
        for value, g in s.groupby(column):
            per_report = g.groupby("change")[code].max()
            content.append({"comparison": name, column_label(column): value, "reports": g.change.nunique(),
                            "comments": len(g), "comments_with_code": int(g[code].sum()),
                            "share_of_comments": round(g[code].mean(), 3),
                            "reports_with_code": int(per_report.sum())})
    content = pd.DataFrame(content)
    content.to_csv(OUT / "reading_content.csv", index=False)

    pd.set_option("display.width", 200)
    print(topics.pivot(index="topic", columns="group", values=["comments", "share_substantive"]).loc[TOPICS])
    print()
    print(reports.groupby("group").main_topic.value_counts().unstack(fill_value=0))
    print(reports.groupby(["group", "spec"]).design_share.agg(["count", "median", "mean"]).round(2))
    print()
    print(content.to_string(index=False))


def column_label(column):
    return {"has_test_first": "group_value", "short_no_rationale": "group_value",
            "zuul_failed_any": "group_value"}[column]


if __name__ == "__main__":
    main()
