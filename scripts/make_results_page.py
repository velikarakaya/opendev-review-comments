#!/usr/bin/env python3
"""Build results/overview.html: the study from download to results, on one simple page.

Every number is read from data/november/ and results/, and the hypotheses are copied from
DECISIONS.md. The figure is embedded, so the page works offline. Run after analyse.py and
sensitivity.py:
  .venv/bin/python scripts/make_results_page.py
"""
import base64
import html
import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
from analyse import AMENDED, COUNT, CURRENT_HYPOTHESES, gini, hypotheses, load, several_cutoffs, top_share  # noqa: E402
from check_hand_labels import kappa  # noqa: E402
from plot_hypotheses import quarters  # noqa: E402

DATA = Path("data/november")
RESULTS = Path("results")
PAGE = RESULTS / "overview.html"

# What each test compares, in words. Binary tests: (true group, false group).
COMPARED = {
    "H1 lines": "Lines changed (first patch set)",
    "H1 files": "Files changed (first patch set)",
    "H3a no test file": ("No test file", "With a test file", "code changes only"),
    "H4 core files": "Share of the report's code files that the project changes most often ({projects} largest projects)",
    "H6 newcomer": ("Author has fewer than 3 earlier changes in the project", "Other authors", None),
    "H7 CI failure": ("Zuul CI failed at least once", "Zuul CI never failed", None),
    "H3b short message": ("Commit message of {words} words or fewer, no bug link", "Other messages", None),
    "H3b subject only": ("Commit message is only a subject line, no bug link", "Other messages", None),
    "H8 wait for review": "Hours from ready for review to the first human review",
    "E1 lines added": "Lines added (first patch set)",
    "E1 lines deleted": "Lines deleted (first patch set)",
    "E2 spec project": ("Design specification project (name ends in -specs)", "Other projects", None),
}
# Exploratory questions added after the first results (DECISIONS.md, 2026-12-19).
EXPLORATORY = {"E1": "lines added", "E2": "design specs"}


def esc(value):
    return html.escape(str(value))


def table(header, rows):
    head = "".join(f"<th>{h}</th>" for h in header)
    body = "".join("<tr>" + "".join(f"<td>{c}</td>" for c in row) + "</tr>" for row in rows)
    return f"<table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table>"


def image(path, alt):
    data = base64.b64encode(Path(path).read_bytes()).decode()
    return f'<img src="data:image/png;base64,{data}" alt="{esc(alt)}">'


def verdict(rho, p):
    if p >= 0.05:
        return '<span class="ns">No clear difference</span>'
    return '<span class="yes">Supported</span>' if rho > 0 else '<span class="no">Opposite</span>'


# Why each group was to be left out, as decided before any test; now a check (D03) (docs/analysis_plan.md, G5 and
# Q3-Q5), and one example report of each group.
LEFT_OUT = [
    ("OpenStack Release Bot", "Q3: “They are not human-authored, same logic as the AI agent.” "
     "Identified by account.", 1017650),
    ("OpenStack Proposal Bot", "Q3: as above.", 1016293),
    ("AI agent (Sword Nimi)", "G5: “changes authored by AI agents (identified by account, not by comment "
     "outcome)”. Q4: all of them, in every project.", 1016517),
    ("DNM in title", "G5: “excludes changes with ‘DNM’/‘do not merge’ in the title”, chosen from the "
     "option “which are test patches”. Q5: “Apply the rule mechanically: any title containing ‘DNM’ is "
     "excluded”.", 1016118),
]


# The decisions on how things are measured (DECISIONS.md and docs/analysis_plan.md).
DECISIONS = [
    ("Which reports", "Closed (merged or abandoned) from 2026-11-01 to 2026-12-01 UTC. The closing time "
     "is checked for each report: the submit time, or the last “Abandoned” message.", "Scope"),
    ("What is counted", "Comments by reviewers who are not the report's author: people (as Thongtanunam et "
     "al., EMSE 2017) and AI code reviewers (Archon, teim-ci). Not counted: linters, the author's replies, "
     "CI build results, and CI commands such as “recheck” that ask CI to run again. People only, and with "
     "linters and author replies, are checks.",
     "Decision list checked; Recheck not counted; AI code reviewers counted"),
    ("“Several”", "Not defined by the task, so taken from the data: more comments than the median report "
     "({above the median} or more), the top quarter ({top quarter}+), the top tenth ({top tenth}+) and the top 5% "
     "({top 5%}+). Decided after the first "
     "results; the tests use the full count, so they do not depend on it.", "“Several” from the data"),
    ("When the hypotheses were written", "Before any test. The decisions were pushed to GitHub before the "
     "first test ran, so the order can be checked.", "5"),
    ("Main tests", "H1, H3a, H4, H6 and H7, corrected for running six tests. H2, H3b and H8 are "
     "exploratory; H5 is read by hand.", "G4, M3"),
    ("Size (H1, H2)", "Lines and files of the first patch set, before any review could change it. "
     "Translation, lock, generated and vendor files are not counted.", "H1, section 7"),
    ("Test files (H3a)", "A folder named test or tests, or a file name starting with test_ or ending "
     "with _test. Only reports that change code are compared.", "Section 7"),
    ("Short message (H3b)", "{words} words or fewer (the shortest quarter of all 4,202) and no bug link. "
     "Against 50 hand labels: kappa 0.55 on the original 26-word cut-off (below the 0.6 bar, so kept "
     "exploratory even though the recomputed {words}-word cut-off gives kappa {kappa:.2f}).", "H3b definitions"),
    ("Core files (H4)", "The 10% of files changed most often in the project in the 12 months before the "
     "report, counting code files only; files tied at the cut-off are included. Only the {projects} projects with "
     "20 or more reports.", "H4, K1-K3, T1"),
    ("Newcomer (H6)", "Fewer than 3 earlier merged or abandoned changes in the same project.", "H6"),
    ("CI failure (H7)", "Zuul voted Verified -1 or -2 at least once. Other CI systems are not used.", "H7"),
    ("Waiting time (H8)", "Hours from ready for review to the first comment or vote by a person.",
     "H8, Q13, V1"),
    ("How it is tested", "Rank correlation (Spearman) for each hypothesis, and one model with all "
     "predictors together (hurdle model, errors grouped by project).", "G3, Q9"),
]

# Each sensitivity run: the assumption it checks and the alternative.
ASSUMPTIONS = {
    "without bots, AI agent and DNM (3,413)": ("All 4,202 reports", "Leave out reports by bots, the AI agent and DNM"),
    "people only, no AI reviewers": ("People and AI code reviewers are counted",
                                     "Count only reviewers who are people"),
    "with linters and author replies": ("Linters and the author's replies are not counted",
                                        "Also count linters and the author's replies"),
    "final patch set": ("Size and test files are measured on the first patch set", "Use the final patch set"),
    "inline comments only": ("All reviewer comments count", "Only comments on lines of code"),
    "including CI commands": ("“recheck” and other CI commands are not counted", "Count them as comments"),
    "master/main only": ("Reports on every branch", "Only reports on the main branch"),
    "YAML as code": ("YAML files are not code (H3a)", "YAML files count as code"),
    "H4 any file": ("Core files are ranked among code files (H4)", "Rank all files"),
    "H4 touches any core file": ("H4 uses the share of core files", "Touches at least one core file"),
    "H6 OpenDev-wide": ("Newcomer = new to the project (H6)", "New to OpenDev as a whole"),
    "H7 failed on final patch set": ("CI failed at least once (H7)", "CI failed on the final patch set"),
    "merged": ("Merged and abandoned reports together", "Merged only"),
    "abandoned": ("Merged and abandoned reports together", "Abandoned only"),
    "open <=30 days": ("Reports of any age together", "Open 30 days or less"),
    "open 31-365 days": ("Reports of any age together", "Open 31 to 365 days"),
    "open >365 days": ("Reports of any age together", "Open more than a year"),
}


def same_result(same_direction, significant, primary_significant):
    """A check gives the main result again: the same direction and p < 0.05 when the main
    test was significant, and p >= 0.05 when it was not."""
    same_direction, significant, primary_significant = (
        x.astype(bool) for x in (same_direction, significant, primary_significant))
    return (same_direction & significant).where(primary_significant, ~significant)


def several(s):
    """Share of reports with 2 or more comments ("several")."""
    return f"<b>{(s[COUNT] >= 2).mean():.0%}</b>"


def facts(d, variables):
    """Numbers the page's text refers to, read from the data."""
    hand = json.loads((DATA / "hand_checks.json").read_text(encoding="utf-8")).get("h3b", {})
    short = dict(zip(variables.change.astype(str), variables.short_no_rationale))
    pairs = [(short[c], v["label"] == "N") for c, v in hand.items() if v.get("label") in ("Y", "L", "N")]
    return {"words": int(variables[variables.short_message].message_words.max()),
            "projects": pd.read_csv(DATA / "core_files.csv").project.nunique(),  # H4: 20+ reports
            "kappa": kappa(pairs),
            **dict(several_cutoffs(d[COUNT]))}


def result_in_words(what, row, d):
    """Share with several comments in the two groups, or in the lowest and highest group of
    the figure (quarters of reports; for H4, no core file against only core files)."""
    s = d.query(row.subset) if isinstance(row.subset, str) else d
    if isinstance(what, tuple):
        yes, no, note = what
        x = s[row.predictor]
        return (f"{esc(yes)}: {several(s[x])} get 2 or more comments<br>"
                f"{esc(no)}: {several(s[~x])}" + (f" <small>({esc(note)})</small>" if note else ""))
    x = s[row.predictor]
    if row.test == "H4 core files":
        low, high = s[x == 0], s[x == 1]
        low_name, high_name = "none of its code files is a core file", "all its code files are core files"
    else:
        group, names = quarters(x)
        low, high = s[group == 0], s[group == len(names) - 1]
        low_name, high_name = f"lowest quarter ({names[0]})", f"highest quarter ({names[-1]})"
    return (f"{esc(what)}<br>{esc(low_name)}: {several(low)} get 2 or more comments<br>"
            f"{esc(high_name)}: {several(high)}")


def main():
    changes = pd.read_csv(DATA / "changes.csv")
    variables = pd.read_csv(DATA / "variables.csv")
    tests = pd.read_csv(RESULTS / "tests.csv").query("group == 'primary'")
    sens = pd.read_csv(RESULTS / "sensitivity.csv").query("kind == 'spearman' and variant != 'primary'")
    h2 = pd.read_csv(RESULTS / "h2.csv").query("group == 'primary'").set_index("measure")
    d = load()
    primary = changes[changes.change.isin(d.change)]
    top15 = int(primary.project.value_counts().head(15).sum())
    parts = json.loads(Path("data/november/collection.json").read_text())["parts"]
    collected = "; ".join(f"{name} {t['first']}" + ("" if t["first"] == t["last"] else f" to {t['last']}")
                          for name, t in parts.items())
    f = facts(d, variables)
    fill = lambda v: v.format(**f) if isinstance(v, str) else v
    compared = {k: tuple(map(fill, v)) if isinstance(v, tuple) else fill(v) for k, v in COMPARED.items()}

    # 1. Data
    merged = (changes.status == "MERGED").sum()
    left_out = variables.excluded.value_counts()
    kinds = [("Comments by reviewers who are people (not the author)", primary.comments_people.sum(), "counted"),
             ("Comments by AI code reviewers (Archon, teim-ci)", primary.ai_review.sum(), "counted"),
             ("Comments by linters (Zuul line comments such as “pep8: …”)", primary.automated_review.sum(), "not counted"),
             ("Replies by the report's author", primary.author_replies.sum(), "not counted"),
             ("CI commands typed by people (“recheck”, “run-…”)", primary.ci_commands.sum(), "not counted"),
             ("CI build results (bots reporting test runs)", primary.ci_status.sum(), "not counted")]
    kind_rows = [(esc(k), f"{n:,}", esc(c)) for k, n, c in kinds]
    left_rows = []
    for group, reason, number in LEFT_OUT:
        ex = changes.set_index("change").loc[number]
        plural = lambda n, word: f"{n} {word}" + ("" if n == 1 else "s")
        example = (f'<a href="{esc(ex.url)}">{number}</a> “{esc(ex.subject)}”: '
                   f"{plural(ex.comments, 'review comment')}, {plural(ex.ci_status, 'CI result')}")
        left_rows.append((esc(group), f"{left_out[group]:,}", esc(reason), example))

    # 2. Distribution
    counts = primary[COUNT]
    at_least = [(esc(name), f"{k} or more", f"{(counts >= k).sum():,}", f"{(counts >= k).mean():.0%}")
                for name, k in several_cutoffs(counts)]
    figure = base64.b64encode(Path("figures/comment_distribution.png").read_bytes()).decode()
    concentration = [("Gini (0 = every report gets the same, 1 = one report gets all)", f"<b>{gini(counts):.2f}</b>")]
    concentration += [(f"Share of all comments that go to the top {t:.0%} of reports", f"<b>{top_share(counts, t):.0%}</b>")
                      for t in (0.01, 0.05, 0.10, 0.25)]
    # Does the long tail come from CI? The same measures on the raw count and on CI alone.
    measures = [("Every comment and message (raw)", primary.all_comments),
                ("Review comments (the count used)", primary[COUNT]),
                ("CI commands typed by people (“recheck”)", primary.ci_commands),
                ("CI build results (bots)", primary.ci_status)]
    raw_rows = [(esc(name), f"{c.sum():,}", f"{c.median():g}", f"{c.max():,}", f"{top_share(c, 0.05):.0%}",
                 f"{gini(c):.2f}") for name, c in measures]

    # 3. Hypotheses, aligned with latest decisions (verbatim pre-registered wording stays in DECISIONS.md)
    hyp_rows = [(f"<b>{h}</b>", esc(name),
                 esc(CURRENT_HYPOTHESES[h]) + (
                     f'<br><span class="note">Amended before testing; first written as '
                     f'"{esc(text.rstrip("."))}".</span>' if h in AMENDED else ""))
                for h, name, text in hypotheses()]

    # 4. Results
    subsets = {"H3a no test file": "~no_code_first", "H4 core files": "files > 0",
               "H8 wait for review": "hours_to_first_review.notna()"}
    rows = []
    for _, r in tests.iterrows():
        r = r.copy()
        r["subset"] = subsets.get(r.test)
        p = r.p_holm if r.family == "holm" else r.p
        checks = sens[sens.test == r.test]
        kept = same_result(checks.same_direction, checks.significant, checks.primary_significant)
        held = f"{kept.sum()} of {len(checks)}" if len(checks) else "–"
        rows.append((f"<b>{esc(r.hypothesis)}</b>", result_in_words(compared[r.test], r, d), verdict(r.rho, p),
                     held,
                     "" if r.family == "holm" else "<small>exploratory</small>"))
    h7 = d.groupby("zuul_failed_any").comments_with_ci.apply(lambda c: (c >= 2).mean())
    typed = int((d.comments_with_ci - d[COUNT]).sum())
    h7_check = sens[(sens.variant == "including CI commands") & (sens.test == "H7 CI failure")].iloc[0]
    h7_main = tests.set_index("test").loc["H7 CI failure"]
    h7_note = (f"{typed:,} comments are “recheck” or other CI commands typed by reviewers (non-authors; "
               f"{int(d.ci_commands.sum()):,} including authors); they are not counted. Counted, H7 would be "
               f"rho {h7_check.estimate:.2f} instead of {h7_main.rho:.2f}: "
               f"<b>{h7[True]:.0%}</b> of reports where CI failed would get 2 or more comments, against "
               f"<b>{h7[False]:.0%}</b> where it never failed.")
    h2_text = (f"Very small reports ({esc(h2.loc['comments'].very_small_lines)} lines) get "
               f"<b>{h2.loc['comments per changed line'].mean_small:.2f}</b> comments per changed line, "
               f"medium reports ({esc(h2.loc['comments'].medium_lines)} lines) "
               f"<b>{h2.loc['comments per changed line'].mean_medium:.2f}</b>. In plain counts they get fewer "
               f"comments "
               f"(<b>{h2.loc['comments'].mean_small:.1f}</b> vs <b>{h2.loc['comments'].mean_medium:.1f}</b> on average).")

    names = {h: f"{h} ({name})" for h, name, _ in hypotheses()}
    names.update({h: f"{h} ({name}, exploratory)" for h, name in EXPLORATORY.items()})
    figures = "".join(
        f'<h3>{esc(names[h])}</h3><figure>{image(f"figures/{h.lower()}.png", names[h])}</figure>'
        for h in ("H1", "H2", "H3", "H4", "H6", "H7", "H8", "E1", "E2"))
    cases = pd.read_csv(DATA / "cases.csv")
    case_rows = [(f"<b>{esc(c.hypothesis)}</b>", esc(c.role), esc(c.rule),
                  f'<a href="{esc(c.url)}">{c.change}</a><br><small>{esc(c.subject)}</small>', c.comments)
                 for c in cases[cases.in_report].itertuples()]


    decision_rows = [(f"<b>{esc(a)}</b>", esc(fill(b)), f"<small>{esc(c)}</small>") for a, b, c in DECISIONS]

    # Checks: each run, how many of the main tests give the same result (same_result).
    all_tests = pd.read_csv(RESULTS / "tests.csv")
    base = tests.set_index("test")
    runs = []
    for name, part in sens.groupby("variant", sort=False):
        runs.append((name, part.test, same_result(part.same_direction, part.significant, part.primary_significant),
                     part.changes.max()))
    for group, part in all_tests[(all_tests.family == "holm") & (all_tests.group != "primary")].groupby("group", sort=False):
        main = base.loc[part.test]
        same = same_result(pd.Series(part.rho.to_numpy() * main.rho.to_numpy() > 0, index=part.index),
                           part.p < 0.05, pd.Series(main.p_holm.to_numpy() < 0.05, index=part.index))
        runs.append((group, part.test, same, part.changes.max()))
    check_rows = []
    for name, names, held, reports in runs:
        if name not in ASSUMPTIONS:
            continue
        assumption, alternative = ASSUMPTIONS[name]
        changed = ", ".join(n for n, h in zip(names, held) if not h)
        result = '<span class="yes">no change</span>' if not changed else f"changes for: {esc(changed)}"
        check_rows.append((esc(assumption), esc(alternative), f"{reports:,}",
                           f"{int(held.sum())} of {len(held)}", result))
    models_sens = pd.read_csv(RESULTS / "sensitivity.csv").query("kind == 'model'")
    model_rows = []
    for name, part in models_sens.groupby("variant", sort=False):
        if part.test.str.startswith("not fitted").any():
            model_rows.append((esc("Reports compared only within their own project"), "not fitted (did not converge)"))
            continue
        kept = (part.same_direction & (part.significant == part.primary_significant)).sum()
        label = ("One count model instead of the two-part model" if name.startswith("plain") else
                 "Number of patch sets and time open held fixed (H7 control)" if name.startswith("H7 control") else
                 ASSUMPTIONS[name][1] + " (two-part model)" if name in ASSUMPTIONS else
                 "Reports compared only within their own project (" + name.split(", ", 1)[1] + ")")
        model_rows.append((esc(label), f"{kept} of {len(part)}"))

    sections = [
        ("data", "1. Data", f"""
<p>Every report (Gerrit change) closed on <a href="https://review.opendev.org">review.opendev.org</a>
in November 2026, merged or abandoned. Downloaded with <code>scripts/download_all.py</code>.</p>
<p>Downloaded (times of the saved files, <code>data/november/collection.json</code>): {collected}.</p>
<div class="tiles"><div><span>{len(changes):,}</span>reports closed</div>
<div><span>{merged:,}</span>merged</div><div><span>{len(changes) - merged:,}</span>abandoned</div>
<div><span>{changes.project.nunique():,}</span>projects</div></div>
<h3>Reports tested again without them</h3>
<p>All <b>{len(primary):,} reports</b> are analysed. Before the tests, reports opened by bots or an
AI agent were to be left out because no person wrote them, and “DNM” reports because they are test
patches not meant to be merged (by account or title, never by the number of comments). After the
first results this was changed (D03): all reports are the main analysis, and the
{variables.excluded.isna().sum():,} reports without these groups are a check.</p>
{table(["Group", "Reports", "First reason (quoted from the decisions)", "Example"], left_rows)}
<h3>What counts as a review comment</h3>
{table(["Comments on the {:,} reports".format(len(primary)), "Number", ""], kind_rows)}
<p>All comments of every report, including CI results, are in
<code>data/november/discussions.json.gz</code>.</p>"""),
        ("distribution", "2. Comments per report", f"""
<figure><img src="data:image/png;base64,{figure}" alt="Review comments per report"></figure>
<p>The task does not say what "several" means, so it is taken from the data: more comments than most
reports get. The groups in the figure start at these cut-offs.</p>
{table(["Several means", "Comments", "Reports", "Share"], at_least)}
<h3>How unequal</h3>
<p>Most comments go to a few reports.</p>
<figure>{image("figures/comment_concentration.png", "Lorenz curve and long tail of comments")}</figure>
{table(["", ""], concentration)}
<h3>Per project</h3>
<p>The 15 projects with the most reports ({top15:,} of {len(primary):,} reports), sorted by the share with
2 or more comments.</p>
<figure>{image("figures/comment_projects.png", "Reviewer comments per report in the 15 projects with the most reports")}</figure>
<h3>Raw count against review comments</h3>
<p>The same measures per report, before and after leaving out CI.</p>
{table(["Per report", "Total", "Median", "Maximum", "Top 5% of reports get", "Gini"], raw_rows)}"""),
        ("hypotheses", "3. Hypotheses", f"""
<p>Why do some reports get several comments? Written before any test (copied from DECISIONS.md).</p>
{table(["", "", "Hypothesis"], hyp_rows)}
<p class="note">Every hypothesis is tested on the review comments of section 1. H5 is checked by
reading bot comments (section 5).</p>"""),
        ("decisions", "4. Decisions", f"""
<p>How each thing is measured. The ID in the last column finds the decision, with the exact words and
the reason, in <code>DECISIONS.md</code>.</p>
{table(["", "Decision", "ID"], decision_rows)}"""),
        ("results", "5. Results", f"""
{table(["", "What we compared", "Result", "Holds in other checks", ""], rows)}
<p class="note"><b>Supported</b>: the difference goes the way the hypothesis says and is unlikely to be
chance (p &lt; 0.05; for the six main tests, corrected for testing six at once).
<b>Opposite</b>: it goes the other way. <b>Holds in other checks</b>: how often the same result
comes out when an assumption is made differently (section 6).</p>
<p>{h7_note}</p>
<p class="note"><b>E1</b> and <b>E2</b> were not among the hypotheses: they were added after the first
results, from a comparison with another version of this study, and are exploratory.</p>
<p><b>H2</b> (exploratory): {h2_text}</p>
<h3 style="margin-top:28px">The same results as figures</h3>
<p>Each bar is the share of reports with 2 or more review comments in one group; under the share
are the group's median number of comments and its number of reports.</p>
{figures}
<p class="note">Detailed tables: <code>results/tests.csv</code>, <code>thresholds.csv</code>,
<code>models.csv</code>, <code>sensitivity.csv</code>, <code>h2.csv</code>.</p>"""),
        ("checks", "6. Checks of the assumptions", f"""
<p>Each assumption above could be made differently. Each main test is repeated with the other choice;
the table shows how many of the main tests give the same result (the same direction and p &lt; 0.05, or again no clear difference).</p>
{table(["Assumption", "Tested instead", "Reports", "Main tests unchanged", "Result"], check_rows)}
<p>The model with all predictors together, fitted two other ways (terms with the same direction and
significance):</p>
{table(["Fitted instead", "Terms unchanged"], model_rows)}"""),
        ("cases", "7. Cases", f"""
<p>Two reports for each hypothesis, chosen on purpose by a written rule (<code>scripts/draw_cases.py</code>),
not by hand and not at random. Among the reports in the situation the hypothesis describes, <b>fits</b> is
the most typical report with 2 or more reviewer comments (comment count closest to that group's median),
and <b>goes against</b> is the report in the same situation with no comments that is closest in size to
it. Case studies cover the five confirmatory hypotheses (H1, H3a, H4, H6, H7); the
exploratory ones (H2, H3b, H5, H8) are reported from the full data only.</p>
{table(["", "", "Situation", "Report", "Review comments"], case_rows)}
<p class="pending">Reading and discussion: not done yet.</p>"""),
        ("report", "8. Report", '<p class="pending">Not written yet.</p>'),
    ]
    nav = "".join(f'<a href="#{i}">{esc(t)}</a>' for i, t, _ in sections)
    body = "".join(f'<section id="{i}"><h2>{esc(t)}</h2>{content}</section>' for i, t, content in sections)
    PAGE.write_text(f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Why do some OpenDev reports get several review comments?</title><style>{CSS}</style></head>
<body><header><h1>Why do some OpenDev reports get several review comments?</h1></header>
<nav><div>{nav}</div></nav><main>{body}</main></body></html>
""", encoding="utf-8")
    print(f"Wrote {PAGE}")


CSS = """
:root{--text:#191919;--muted:#666;--line:#e2e2de;--panel:#f6f6f4;--yes:#006c10;--no:#b42b2c}
@media (prefers-color-scheme:dark){:root{--text:#efefef;--muted:#9c9c9c;--line:#333;--panel:#222;
--yes:#0aac23;--no:#eb6263}body{background:#191919}}
body{margin:0;font:15px/1.55 system-ui,-apple-system,Segoe UI,sans-serif;color:var(--text)}
header,main,nav div{max-width:1000px;margin:auto;padding:0 28px}header{padding-top:24px}
h1{font-size:24px}nav{position:sticky;top:0;background:inherit;border-bottom:1px solid var(--line)}
@media (prefers-color-scheme:dark){nav{background:#191919}}@media (prefers-color-scheme:light){nav{background:#fff}}
nav div{display:flex;gap:18px;padding-top:8px;padding-bottom:8px}nav a{color:var(--muted);text-decoration:none}
section{padding:24px 0;border-bottom:1px solid var(--line)}h2{font-size:20px;margin:0 0 8px}h3{font-size:16px}
table{border-collapse:collapse;margin:8px 0}th,td{padding:6px 10px;border-bottom:1px solid var(--line);
text-align:left;vertical-align:top}th{color:var(--muted);font-size:13px}
code{background:var(--panel);padding:1px 4px;border-radius:4px;font-size:13px}
.tiles{display:flex;gap:12px;flex-wrap:wrap}.tiles div{background:var(--panel);border-radius:8px;
padding:10px 16px;color:var(--muted);font-size:13px}.tiles span{display:block;font-size:22px;font-weight:600;
color:var(--text)}figure{margin:8px 0}img{max-width:100%;border-radius:6px}
.yes{color:var(--yes);font-weight:600}.no{color:var(--no);font-weight:600}.ns{color:var(--muted)}
small,.note{color:var(--muted)}.note{font-size:13px}.pending{background:var(--panel);padding:12px 16px;border-radius:8px}
"""


if __name__ == "__main__":
    main()
