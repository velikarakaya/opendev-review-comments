#!/usr/bin/env python3
"""Build results/overview.html: the study from download to results, on one simple page.

Every number is read from data/november/ and results/, and the hypotheses are copied from
DECISIONS.md. The figure is embedded, so the page works offline. Run after analyse.py and
sensitivity.py:
  .venv/bin/python scripts/make_results_page.py
"""
import base64
import html
import re
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
from analyse import COUNT, load  # noqa: E402

DATA = Path("data/november")
RESULTS = Path("results")
PAGE = RESULTS / "overview.html"

# What each test compares, in words. Binary tests: (true group, false group).
COMPARED = {
    "H1 lines": "Lines changed (first patch set)",
    "H1 files": "Files changed (first patch set)",
    "H3a no test file": ("No test file", "With a test file", "code changes only"),
    "H4 core files": "Share of the report's code files that the project changes most often (46 largest projects)",
    "H6 newcomer": ("Author has fewer than 3 earlier changes in the project", "Other authors", None),
    "H7 CI failure": ("Zuul CI failed at least once", "Zuul CI never failed", None),
    "H3b short message": ("Commit message of 26 words or fewer, no bug link", "Other messages", None),
    "H3b subject only": ("Commit message is only a subject line, no bug link", "Other messages", None),
    "H8 wait for review": "Hours from ready for review to the first human review",
}


def esc(value):
    return html.escape(str(value))


def table(header, rows):
    head = "".join(f"<th>{h}</th>" for h in header)
    body = "".join("<tr>" + "".join(f"<td>{c}</td>" for c in row) + "</tr>" for row in rows)
    return f"<table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table>"


def hypotheses():
    text = Path("DECISIONS.md").read_text(encoding="utf-8")
    block = text.split("## 5. Hypotheses", 1)[1].split("```text", 1)[1].split("```", 1)[0]
    found = re.findall(r"^(H\d) \(([^)]*)\):(.*?)(?=^H\d \(|\Z)", block, re.S | re.M)
    return [(h, name, " ".join(body.split())) for h, name, body in found]


def verdict(rho, p):
    if p >= 0.05:
        return '<span class="ns">No clear difference</span>'
    return '<span class="yes">Supported</span>' if rho > 0 else '<span class="no">Opposite</span>'


# Why each group is left out, as decided before any test (docs/analysis_plan.md, G5 and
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


def several(s):
    """Share of reports with 2 or more comments ("several")."""
    return f"<b>{(s[COUNT] >= 2).mean():.0%}</b>"


# H4's quarters are reports with no core file and with only core files.
QUARTER_NAMES = {"H4 core files": ("none of its code files is a core file", "all its code files are core files")}


def result_in_words(test, row, d):
    """Share with several comments in the two groups, or in the lowest and highest quarter."""
    what = COMPARED[test]
    s = d.query(row.subset) if isinstance(row.subset, str) else d
    if isinstance(what, tuple):
        yes, no, note = what
        x = s[row.predictor]
        return (f"{esc(yes)}: {several(s[x])} get 2 or more comments<br>"
                f"{esc(no)}: {several(s[~x])}" + (f" <small>({esc(note)})</small>" if note else ""))
    x = s[row.predictor]
    low, high = x.quantile([0.25, 0.75])
    low_name, high_name = QUARTER_NAMES.get(test, (f"lowest quarter (≤ {low:g})", f"highest quarter (≥ {high:g})"))
    return (f"{esc(what)}<br>{esc(low_name)}: {several(s[x <= low])} get 2 or more comments<br>"
            f"{esc(high_name)}: {several(s[x >= high])}")


def main():
    changes = pd.read_csv(DATA / "changes.csv")
    variables = pd.read_csv(DATA / "variables.csv")
    tests = pd.read_csv(RESULTS / "tests.csv").query("group == 'primary'")
    sens = pd.read_csv(RESULTS / "sensitivity.csv").query("kind == 'spearman' and variant != 'primary'")
    h2 = pd.read_csv(RESULTS / "h2.csv").query("group == 'primary'").set_index("measure")
    d = load()
    primary = changes[changes.change.isin(d.change)]

    # 1. Data
    merged = (changes.status == "MERGED").sum()
    left_out = variables.excluded.value_counts()
    kinds = [("Comments by reviewers (people)", primary.human_comments.sum(), "counted"),
             ("Comments by review bots (code review agents, linters)", primary.automated_review.sum(), "counted"),
             ("Replies by the report's author", primary.author_replies.sum(), "counted"),
             ("CI build results (bots reporting test runs)", primary.ci_status.sum(), "not counted")]
    kind_rows = [(esc(k), f"{n:,}", esc(c)) for k, n, c in kinds]
    left_rows = []
    for group, reason, number in LEFT_OUT:
        ex = changes.set_index("change").loc[number]
        plural = lambda n, word: f"{n} {word}" + ("" if n == 1 else "s")
        example = (f'<a href="{esc(ex.url)}">{number}</a> “{esc(ex.subject)}”: '
                   f"{plural(ex.comments, 'review comment')} ({ex.human_comments} by people, "
                   f"{ex.automated_review} by review bots, {ex.author_replies} by the author), "
                   f"{plural(ex.ci_status, 'CI result')}")
        left_rows.append((esc(group), f"{left_out[group]:,}", esc(reason), example))

    # 2. Distribution
    counts = primary[COUNT]
    at_least = [(f"{k} or more", f"{(counts >= k).sum():,}", f"{(counts >= k).mean():.0%}") for k in (2, 3, 4, 5, 6)]
    figure = base64.b64encode(Path("figures/comment_distribution.png").read_bytes()).decode()

    # 3. Hypotheses, word for word
    hyp_rows = [(f"<b>{h}</b>", esc(name), esc(text)) for h, name, text in hypotheses()]

    # 4. Results
    subsets = {"H3a no test file": "~no_code_first", "H4 core files": "files > 0",
               "H8 wait for review": "hours_to_first_review.notna()"}
    rows = []
    for _, r in tests.iterrows():
        r = r.copy()
        r["subset"] = subsets.get(r.test)
        p = r.p_holm if r.family == "holm" else r.p
        checks = sens[sens.test == r.test]
        held = f"{(checks.same_direction & checks.significant).sum()} of {len(checks)}" if len(checks) else "–"
        rows.append((f"<b>{esc(r.hypothesis)}</b>", result_in_words(r.test, r, d), verdict(r.rho, p),
                     verdict(r.rho_human, r.p_human), held,
                     "" if r.family == "holm" else "<small>exploratory</small>"))
    h7 = d.groupby("zuul_failed_any").comments_no_ci.apply(lambda c: (c >= 2).mean())
    typed = int((d[COUNT] - d.comments_no_ci).sum())
    h7_note = (f"{typed:,} of the counted comments are “recheck” or other commands that people type to run "
               f"CI again. Without them, H7 still holds: <b>{h7[True]:.0%}</b> of reports where CI failed get 2 or "
               f"more comments, against <b>{h7[False]:.0%}</b> where it never failed.")
    h2_text = (f"Very small reports ({esc(h2.loc['comments'].very_small_lines)} lines) get "
               f"<b>{h2.loc['comments per changed line'].mean_small:.2f}</b> comments per changed line, "
               f"medium reports ({esc(h2.loc['comments'].medium_lines)} lines) "
               f"<b>{h2.loc['comments per changed line'].mean_medium:.2f}</b>. In plain counts they get fewer "
               f"comments "
               f"(<b>{h2.loc['comments'].mean_small:.1f}</b> vs <b>{h2.loc['comments'].mean_medium:.1f}</b> on average).")

    sections = [
        ("data", "1. Data", f"""
<p>Every report (Gerrit change) closed on <a href="https://review.opendev.org">review.opendev.org</a>
in November 2026, merged or abandoned. Downloaded with <code>scripts/download_all.py</code>.</p>
<div class="tiles"><div><span>{len(changes):,}</span>reports closed</div>
<div><span>{merged:,}</span>merged</div><div><span>{len(changes) - merged:,}</span>abandoned</div>
<div><span>{changes.project.nunique():,}</span>projects</div></div>
<h3>Reports left out</h3>
<p>Reports opened by bots or an AI agent are left out because no person wrote them, and
“DNM” reports because they are test patches not meant to be merged. This was decided before
any test, by account or title, never by the number of comments. That leaves
<b>{len(primary):,} reports</b>. All {len(changes):,} are tested again as a check.</p>
{table(["Left out", "Reports", "Reason (quoted from the decisions)", "Example"], left_rows)}
<h3>What counts as a review comment</h3>
{table(["Comments on the {:,} reports".format(len(primary)), "Number", ""], kind_rows)}
<p>All comments of every report, including CI results, are in
<code>data/november/discussions.json.gz</code>.</p>"""),
        ("distribution", "2. Comments per report", f"""
<figure><img src="data:image/png;base64,{figure}" alt="Review comments per report"></figure>
<p>The task does not say what "several" means, so the results were checked at each of these:</p>
{table(["Comments", "Reports", "Share"], at_least)}"""),
        ("hypotheses", "3. Hypotheses", f"""
<p>Why do some reports get several comments? Written before any test (copied from DECISIONS.md).</p>
{table(["", "", "Hypothesis"], hyp_rows)}
<p class="note">Every hypothesis is tested on the review comments of section 1; the result on
human comments only is shown next to it. H7 was changed before testing to "get more code review
comments". H5 is checked by reading bot comments (section 5).</p>"""),
        ("results", "4. Results", f"""
{table(["", "What we compared", "Result", "Human comments only", "Holds in other checks", ""], rows)}
<p class="note"><b>Supported</b>: the difference goes the way the hypothesis says and is unlikely to be
chance (p &lt; 0.05; for the six main tests, corrected for testing six at once).
<b>Opposite</b>: it goes the other way. <b>Holds in other checks</b>: the same result when the
test is repeated a different way, for example with all {len(changes):,} reports, merged only,
or inline comments only.</p>
<p>{h7_note}</p>
<p><b>H2</b> (exploratory): {h2_text}</p>
<p class="note">Detailed tables: <code>results/tests.csv</code>, <code>thresholds.csv</code>,
<code>models.csv</code>, <code>sensitivity.csv</code>, <code>h2.csv</code>.</p>"""),
        ("cases", "5. Cases", '<p class="pending">Not done yet.</p>'),
        ("report", "6. Report", '<p class="pending">Not written yet.</p>'),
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
