#!/usr/bin/env python3
"""Summarise Veli's reading of the drawn reports (exploratory, docs/reading_codebook.md).

Reads Veli's labels per report (data/november/reading_by_veli.csv: main topic, and y/n for
asks_tests, asks_why, mentions_ci) with the group from reading_discussions.json.gz and the report
variables. Only labelled rows are used. Writes results/reading_reports.csv (one row per report)
and results/reading_summary.csv (the E3, H3a, H3b and H7 counts), and prints them.
Run from the repository root: python3 scripts/analyse_reading.py
"""
import gzip
import json
from pathlib import Path

import pandas as pd

DATA, OUT = Path("data/november"), Path("results")
TOPICS = ["D", "B", "T", "X", "S", "P"]


def main():
    labels = pd.read_csv(DATA / "reading_by_veli.csv", dtype={"change": int})
    labels = labels[labels.main_topic.notna()]
    drawn = json.load(gzip.open(DATA / "reading_discussions.json.gz", "rt", encoding="utf-8"))
    group = pd.DataFrame([{"change": r["change"], "group": r["group"]} for r in drawn])
    variables = pd.read_csv(DATA / "variables.csv")[
        ["change", "has_test_first", "no_code_first", "short_no_rationale", "zuul_failed_any"]]
    d = labels.merge(group, on="change", how="left").merge(variables, on="change", how="left")
    assert d.group.notna().all() and d.has_test_first.notna().all()
    assert d.main_topic.isin(TOPICS).all()
    for c in ("asks_tests", "asks_why", "mentions_ci"):
        assert d[c].isin(["y", "n"]).all(), c
    d["spec"] = d.project.str.endswith("-specs")
    d["kind"] = d.group + d.spec.map({True: " spec", False: " code"})
    d.drop(columns=["note"]).to_csv(OUT / "reading_reports.csv", index=False)

    rows = []
    # E3: main topic per group (and top split into specs and code).
    for name, g in [("top", d[d.group == "top"]), ("top spec", d[d.kind == "top spec"]),
                    ("top code", d[d.kind == "top code"]), ("compare", d[d.group == "compare"])]:
        for t in TOPICS:
            rows.append({"question": "E3 main topic", "subset": name, "value": t,
                         "reports": int((g.main_topic == t).sum()), "of": len(g)})
    # H3a, H3b, H7: share of reports where the thing happens at least once.
    # H3a uses code reports only (codebook; the specs have no code in patch set 1).
    code_reports = d[d.no_code_first == False]  # noqa: E712
    for q, by, code, subset in (("H3a asks for tests", "has_test_first", "asks_tests", code_reports),
                                ("H3b asks why", "short_no_rationale", "asks_why", d),
                                ("H7 mentions CI", "zuul_failed_any", "mentions_ci", d)):
        for value, g in subset.groupby(by):
            rows.append({"question": q, "subset": f"{by}={bool(value)}", "value": "y",
                         "reports": int((g[code] == "y").sum()), "of": len(g)})
    out = pd.DataFrame(rows)
    out.to_csv(OUT / "reading_summary.csv", index=False)
    print(f"{len(d)} labelled reports ({(d.group == 'top').sum()} top, {(d.group == 'compare').sum()} compare)")
    print(out[out.reports > 0].to_string(index=False))


if __name__ == "__main__":
    main()
