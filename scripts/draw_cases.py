#!/usr/bin/env python3
"""Draw the case studies by fixed rules, so no case is chosen by hand.

Writes, for the hand-check page (scripts/label_server.py):
  data/november/cases.csv    16 reports, 2 per hypothesis: one that fits it (the
                             situation it describes, several comments) and one that goes
                             against it (the same situation, no comments)
  data/november/h5_bot_comments.csv   20 bot review comments for H5 (7 Archon, 7 teim-ci,
                             6 Zuul) from all reports, each with the replies by people in its thread

"Several" is the top quarter: 5 or more comments (several_cutoffs in analyse.py).
Run from the repository root: .venv/bin/python scripts/draw_cases.py
"""
import gzip
import json
import random

import pandas as pd

from analyse import AMENDED, COUNT, DATA, hypotheses, load, several_cutoffs

SEED = 20261223  # fixed before drawing

# Two reports per hypothesis: one that fits it (the situation it describes, with several
# comments) and one that goes against it (the same situation, no comments).
# (case id, hypothesis, situation in words, situation as a query, which reports).
# {large}, {small} and {long} are the top quarter of lines, the lowest quarter of lines and
# the top quarter of waiting time.
SITUATIONS = [
    ("H1", "Large report (lines in the top quarter)", "lines_first >= {large}", "primary"),
    ("H2", "Very small report (lines in the lowest quarter)", "lines_first > 0 and lines_first <= {small}", "primary"),
    ("H3", "No test file in a code change, or a short commit message without a bug link",
     "(~no_code_first and ~has_test_first) or short_no_rationale", "primary"),
    ("H4", "All of the report's code files are core files", "core_share == 1", "primary"),
    ("H5", "Review bots (Archon, teim-ci, Zuul) commented on lines; fits: a person replied to one",
     "bot_line_comments > 0", "all"),
    ("H6", "Author has fewer than 3 earlier changes in the project", "newcomer_project", "primary"),
    ("H7", "Zuul CI failed at least once", "zuul_failed_any", "primary"),
    ("H8", "Waited longest for the first human review (top quarter)", "hours_to_first_review >= {long}", "primary"),
]
# The 16 cases were drawn on 2026-12-18 with the count then in use, which included CI
# commands ("recheck"); decided 2026-12-19 to keep them, so the draw keeps that count. All
# 16 still fit their rule under the new count (fits: 4+, the new top quarter; against: 0).
DRAWN_ON = "comments_with_ci"
ROLES = [("fits", "and comments_with_ci >= {several}", "with several comments"),
         ("goes against", "and comments_with_ci == 0", "with no comments")]
# The reports drawn on 2026-12-18 (seed above). Kept since, as decided on 2026-12-19: later
# changes to the count and to H8 would make the same seed pick other reports. Each is
# checked against its rule on every run.
DRAWN = {"H1-fits": 1017385, "H1-against": 1015591, "H2-fits": 1014333, "H2-against": 1017283,
         "H3-fits": 969284, "H3-against": 1017437, "H4-fits": 1008155, "H4-against": 1013004,
         "H5-fits": 997050, "H5-against": 1013366, "H6-fits": 1012941, "H6-against": 1013977,
         "H7-fits": 1012531, "H7-against": 928871, "H8-fits": 1011951, "H8-against": 1009576}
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
        f"Not counted: {r.ci_commands} CI commands (\"recheck\", \"run-...\"), {r.ci_status} CI results",
        f"Status: {r.status}, open {r.days_open:.0f} days",
        f"Size: {r.lines_first} lines changed ({r.added_first} added, {r.deleted_first} deleted) in "
        f"{r.files_first} files, on patch set 1 of {r.patch_sets}",
        "  (one report is one commit; each new version of it is a patch set. Size is measured on",
        "   patch set 1, the version reviewers saw first, without translation, lock, generated",
        "   and vendored files.)",
        f"Test file in patch set 1: {yes(r.has_test_first)}",
        f"Author is a newcomer to the project: {yes(r.newcomer_project)}",
        f"Zuul CI failed at least once: {yes(r.zuul_failed_any)}",
        f"Core files: {core}",
        f"Short commit message without a bug link: {yes(r.short_no_rationale)}",
        "Hours from ready for review to the first human review: "
        + ("never reviewed by a person" if pd.isna(r.hours_to_first_review) else f"{r.hours_to_first_review:.1f}"),
        f"Review-bot line comments (Archon, teim-ci, Zuul): {r.bot_line_comments}, "
        f"with a reply by a person: {r.bot_line_replies}",
    ])


def draw_cases(d, everything, rng):
    several = dict(several_cutoffs(d[DRAWN_ON]))["top quarter"]
    values = {"several": several, "large": d.lines_first.quantile(0.75),
              "small": d[d.lines_first > 0].lines_first.quantile(0.25),
              "long": d.hours_to_first_review.quantile(0.75)}
    stated = {h: AMENDED.get(h, text) for h, _, text in hypotheses()}  # word for word, H7 as amended
    rows = []
    for hyp, situation, query, which in SITUATIONS:
        for role, extra, words in ROLES:
            if hyp == "H5":  # fits: a person replied to a bot comment; against: nobody did
                extra = "and bot_line_replies > 0" if role == "fits" else "and bot_line_replies == 0"
                words = "a person replied" if role == "fits" else "no person replied"
            data = d if which == "primary" else everything
            pool = data.query(f"({query}) {extra}".format(**values)).sort_values("change")
            case = f"{hyp}-{'fits' if role == 'fits' else 'against'}"
            if case in DRAWN:
                if DRAWN[case] not in set(pool.change):
                    raise SystemExit(f"{case}: report {DRAWN[case]} no longer fits its rule")
                r = pool[pool.change == DRAWN[case]].iloc[0]
            else:
                r = pool.iloc[rng.randrange(len(pool))]
            rows.append({"case": case, "hypothesis": hyp,
                         "hypothesis_text": stated[hyp],
                         "role": role, "rule": f"{situation.split(';')[0]}, {words}",
                         "drawn_from": f"{len(pool):,} reports", "change": r.change, "project": r.project,
                         "url": r.url, "subject": r.subject, "comments": int(r[COUNT]), "details": details(r)})
    return pd.DataFrame(rows), values


def bot_line_flags(discussions):
    """Per report: line comments by the H5 review bots, and how many got a reply by a person."""
    accounts = {a for a, _ in H5_ACCOUNTS}
    rows = []
    for c in discussions:
        bots = [x for x in c["comments"] if x["author"] in accounts and x["kind"] != "message"]
        replied = sum(any(not y["is_bot"] for y in thread_replies(x["id"], c["comments"])) for x in bots)
        rows.append({"change": c["change"], "bot_line_comments": len(bots), "bot_line_replies": replied})
    return pd.DataFrame(rows)


def thread_replies(comment_id, comments):
    """Every comment in the thread below this one, oldest first."""
    below, frontier = [], {comment_id}
    while frontier:
        found = [c for c in comments if c.get("in_reply_to") in frontier]
        below += found
        frontier = {c["id"] for c in found}
    return sorted(below, key=lambda c: c["date"])


def draw_h5(discussions, rng):
    """From all 4,202 reports: the H5 plan does not limit it to the primary reports, and
    Archon's line comments are almost all on the AI agent's reports (359 of 364)."""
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
    discussions = json.load(gzip.open(DATA / "discussions.json.gz", "rt", encoding="utf-8"))
    changes = pd.read_csv(DATA / "changes.csv", usecols=["change", "url", "subject", "status"])
    everything = (load(primary_only=False).drop(columns=["status"]).merge(changes, on="change")
                  .merge(bot_line_flags(discussions), on="change"))
    d = everything[everything.excluded.isna()].copy()
    rng = random.Random(SEED)
    cases, values = draw_cases(d, everything, rng)
    cases.to_csv(DATA / "cases.csv", index=False)
    h5 = draw_h5(discussions, random.Random(SEED))  # its own draw, independent of the cases
    h5.to_csv(DATA / "h5_bot_comments.csv", index=False)
    print({k: round(v, 1) for k, v in values.items()})
    print(cases[["case", "change", "drawn_from"]].to_string(index=False))


if __name__ == "__main__":
    main()
