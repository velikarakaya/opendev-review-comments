#!/usr/bin/env python3
"""Draw the case studies by fixed rules, so no case is chosen by hand.

Writes, for the hand-check page (scripts/label_server.py):
  data/november/cases.csv    10 reports: for H1, H6 and H7 a typical case and a
                             counterexample; for H3a and H4 one case each way
  data/november/h5_bot_comments.csv   20 bot review comments for H5 (7 Archon, 7 teim-ci,
                             6 Zuul) from all reports, each with the replies by people in its thread

"Several" is the top quarter: 5 or more comments (several_cutoffs in analyse.py).
Run from the repository root: .venv/bin/python scripts/draw_cases.py
"""
import gzip
import json
import random

import pandas as pd

from analyse import COUNT, DATA, load, several_cutoffs

SEED = 20261223  # fixed before drawing

# (case id, hypothesis, role, rule in words, rule as a query). "large" = lines in the top
# quarter; {several} and {large} are filled in below.
CASES = [
    ("H1-typical", "H1", "typical", "Large report (lines in the top quarter) with several comments",
     "lines_first >= {large} and comments >= {several}"),
    ("H1-counter", "H1", "counterexample", "Large report with no comments",
     "lines_first >= {large} and comments == 0"),
    ("H6-typical", "H6", "typical", "Newcomer's report with several comments",
     "newcomer_project and comments >= {several}"),
    ("H6-counter", "H6", "counterexample", "Newcomer's report with no comments",
     "newcomer_project and comments == 0"),
    ("H7-typical", "H7", "typical", "CI failed, several comments",
     "zuul_failed_any and comments >= {several}"),
    ("H7-counter", "H7", "counterexample", "CI failed, no comments",
     "zuul_failed_any and comments == 0"),
    ("H3a-hypothesis", "H3a", "as the hypothesis says", "Code change without a test file, several comments",
     "~no_code_first and ~has_test_first and comments >= {several}"),
    ("H3a-observed", "H3a", "as the data shows", "Code change with a test file, several comments",
     "~no_code_first and has_test_first and comments >= {several}"),
    ("H4-hypothesis", "H4", "as the hypothesis says", "All code files are core files, several comments",
     "core_share == 1 and comments >= {several}"),
    ("H4-observed", "H4", "as the data shows", "No code file is a core file, several comments",
     "files > 0 and core_share == 0 and comments >= {several}"),
]
H5_ACCOUNTS = [("Archon [review agent]", 7), ("teim-ci", 7), ("Zuul", 6)]


def details(r):
    """The facts of one report, as plain lines for the page."""
    yes = lambda v: "yes" if v else "no"
    if pd.isna(r.core_share):
        core = "not measured (project not among the 46 with 20+ reports, or no code files)"
    else:
        core = f"{r.core_share:.0%} of its {int(r.files)} code files"
    return "\n".join([
        f"{r.subject}",
        "",
        f"Review comments: {r[COUNT]}  (people {r.human_comments}, review bots {r.automated_review}, "
        f"author {r.author_replies})",
        f"Status: {r.status}, open {r.days_open:.0f} days, {r.patch_sets} patch sets",
        f"First patch set: {r.lines_first} lines, {r.files_first} files, test file: {yes(r.has_test_first)}",
        f"Author is a newcomer to the project: {yes(r.newcomer_project)}",
        f"Zuul CI failed at least once: {yes(r.zuul_failed_any)}",
        f"Core files: {core}",
    ])


def draw_cases(d, rng):
    several = dict(several_cutoffs(d[COUNT]))["top quarter"]
    large = d.lines_first.quantile(0.75)
    rows = []
    for case, hyp, role, rule, query in CASES:
        pool = d.query(query.format(several=several, large=large)).sort_values("change")
        r = pool.iloc[rng.randrange(len(pool))]
        rows.append({"case": case, "hypothesis": hyp, "role": role, "rule": rule,
                     "drawn_from": f"{len(pool):,} reports", "change": r.change, "project": r.project,
                     "url": r.url, "details": details(r)})
    return pd.DataFrame(rows), several, large


def thread_replies(comment_id, comments):
    """Every comment in the thread below this one, oldest first."""
    below, frontier = [], {comment_id}
    while frontier:
        found = [c for c in comments if c.get("in_reply_to") in frontier]
        below += found
        frontier = {c["id"] for c in found}
    return sorted(below, key=lambda c: c["date"])


def draw_h5(rng):
    """From all 4,202 reports: the H5 plan does not limit it to the primary reports, and
    Archon's line comments are almost all on the AI agent's reports (359 of 364)."""
    discussions = json.load(gzip.open(DATA / "discussions.json.gz", "rt", encoding="utf-8"))
    by_change = {c["change"]: c["comments"] for c in discussions}
    rows = []
    for account, n in H5_ACCOUNTS:
        pool = sorted((c for cs in by_change.values() for c in cs
                       if c["author"] == account and c["kind"] != "message"), key=lambda c: c["id"])
        for c in rng.sample(pool, n):
            replies = thread_replies(c["id"], by_change[c["change"]])
            people = [x for x in replies if not x["is_bot"]]
            reply_text = "\n\n".join(f"{x['author']} ({'author of the report' if x['by_author'] else 'reviewer'}):"
                                     f"\n{x['text']}" for x in people) or "(no reply from a person)"
            where = f"{c['file']}, line {c['line']}" if c.get("line") else c["file"]
            rows.append({"comment": c["id"], "account": account, "change": c["change"],
                         "report_left_out": next(x for x in discussions if x["change"] == c["change"])["excluded"] or "",
                         "where": where, "url": c["url"], "bot_comment": c["text"],
                         "human_replies": reply_text, "replies_by_people": len(people)})
    return pd.DataFrame(rows)


def main():
    d = load()
    changes = pd.read_csv(DATA / "changes.csv", usecols=["change", "url", "subject", "status"])
    d = d.drop(columns=["status"]).merge(changes, on="change")
    rng = random.Random(SEED)
    cases, several, large = draw_cases(d, rng)
    cases.to_csv(DATA / "cases.csv", index=False)
    h5 = draw_h5(rng)
    h5.to_csv(DATA / "h5_bot_comments.csv", index=False)
    print(f"Several = {several}+ comments, large = {large:g}+ lines")
    print(cases[["case", "change", "drawn_from"]].to_string(index=False))
    print(h5.groupby("account").replies_by_people.agg(["size", lambda s: (s > 0).sum()]))


if __name__ == "__main__":
    main()
