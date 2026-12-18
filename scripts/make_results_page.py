#!/usr/bin/env python3
"""Build results/overview.html: the study from download to results, on one page.

Every number is read from data/november/ and results/, and the hypotheses are copied
from DECISIONS.md, so the page shows what the scripts produced. Images are embedded,
so the page works offline. Run after analyse.py and sensitivity.py:
  .venv/bin/python scripts/make_results_page.py
"""
import base64
import html
import re
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
from analyse import MODELS, TESTS  # noqa: E402  the test plan, shown as it is in the code

DATA = Path("data/november")
RESULTS = Path("results")
PAGE = RESULTS / "overview.html"
GERRIT = "https://review.opendev.org"


def esc(value):
    return html.escape(str(value))


def num(value, digits=0):
    if pd.isna(value):
        return "–"
    return f"{value:,.{digits}f}"


def pval(p):
    if pd.isna(p):
        return "–"
    if p < 0.001:
        mantissa, exponent = f"{p:.1e}".split("e")
        return f"{mantissa}×10<sup>{int(exponent)}</sup>"
    return f"{p:.3f}"


def table(header, rows, cls=""):
    head = "".join(f"<th>{h}</th>" for h in header)
    body = "".join("<tr>" + "".join(f"<td>{c}</td>" for c in row) + "</tr>" for row in rows)
    return f'<div class="scroll"><table class="{cls}"><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>'


def image(path, alt):
    data = base64.b64encode(Path(path).read_bytes()).decode()
    return f'<img src="data:image/png;base64,{data}" alt="{esc(alt)}">'


def hypotheses():
    text = Path("DECISIONS.md").read_text(encoding="utf-8")
    block = text.split("## 5. Hypotheses", 1)[1].split("```text", 1)[1].split("```", 1)[0]
    found = re.findall(r"^(H\d) \(([^)]*)\):(.*?)(?=^H\d \(|\Z)", block, re.S | re.M)
    return [(h, name, " ".join(body.split())) for h, name, body in found]


def signed(value):
    """+0.25 / -0.10, without a sign for values that round to 0."""
    text = f"{value:+.2f}"
    return "0.00" if text in ("+0.00", "-0.00") else text


def direction(rho):
    if pd.isna(rho):
        return "–"
    return '<span class="yes">as hypothesised</span>' if rho > 0 else '<span class="no">opposite</span>'


def rho_chart(tests):
    """Horizontal bars of Spearman rho, one per test, with a zero line."""
    rows = tests.reset_index(drop=True)
    label_w, plot_w, bar_h, gap = 260, 380, 18, 8
    lo, hi = -0.20, 0.30
    x = lambda v: label_w + (v - lo) / (hi - lo) * plot_w
    height = len(rows) * (bar_h + gap) + 40
    parts = [f'<svg viewBox="0 0 {label_w + plot_w + 70} {height}" role="img" '
             f'aria-label="Spearman rho of each test; positive means as hypothesised">']
    for tick in (-0.2, -0.1, 0, 0.1, 0.2, 0.3):
        parts.append(f'<line x1="{x(tick):.1f}" x2="{x(tick):.1f}" y1="0" y2="{height - 30}" '
                     f'class="{"zero" if tick == 0 else "grid"}"/>')
        parts.append(f'<text x="{x(tick):.1f}" y="{height - 12}" class="tick" text-anchor="middle">{tick:g}</text>')
    for i, r in rows.iterrows():
        y = i * (bar_h + gap) + 4
        x0, x1 = sorted((x(0), x(r.rho)))
        parts.append(f'<text x="{label_w - 10}" y="{y + bar_h * 0.72:.1f}" class="label" text-anchor="end">{esc(r.test)}</text>')
        parts.append(f'<g class="bar"><title>{esc(r.test)}: rho {r.rho:+.3f}, {r.changes:,} changes</title>'
                     f'<rect x="{x0:.1f}" y="{y}" width="{max(x1 - x0, 1):.1f}" height="{bar_h}" rx="3"/>'
                     f'<rect class="hit" x="{label_w}" y="{y - gap / 2}" width="{plot_w}" height="{bar_h + gap}"/></g>')
        tx = x1 + 6 if r.rho >= 0 else x0 - 6
        parts.append(f'<text x="{tx:.1f}" y="{y + bar_h * 0.72:.1f}" class="value" '
                     f'text-anchor="{"start" if r.rho >= 0 else "end"}">{signed(r.rho)}</text>')
    parts.append("</svg>")
    return "".join(parts)


def section_collect(changes, variables):
    merged = (changes.status == "MERGED").sum()
    kinds = [("Human review", "human_comments"), ("Automated review (bots that review code)", "automated_review"),
             ("CI status (build results, run triggers)", "ci_status"), ("Author replies", "author_replies")]
    primary = changes[changes.change.isin(variables[variables.excluded.isna()].change)]
    rows = [(name, num(changes[col].sum()), num(primary[col].sum())) for name, col in kinds]
    rows.append(("<b>All comments</b>", f"<b>{num(changes.all_comments.sum())}</b>",
                 f"<b>{num(primary.all_comments.sum())}</b>"))
    size = (DATA / "discussions.json.gz").stat().st_size / 1e6
    return f"""
<p>A change (report) counts as closed in November 2026 when it was merged, or abandoned,
between 2026-11-01 and 2026-12-01 UTC. Gerrit's <code>after:</code>/<code>before:</code>
filters use the last-updated time, so the closing time is checked for each change: the
submit time for merged changes, the latest abandon message for abandoned ones.</p>
<div class="tiles">
  <div><span>{num(len(changes))}</span>closed changes</div>
  <div><span>{num(merged)}</span>merged</div>
  <div><span>{num(len(changes) - merged)}</span>abandoned</div>
  <div><span>{num(changes.project.nunique())}</span>projects</div>
  <div><span>{num(changes.all_comments.sum())}</span>comments and messages</div>
</div>
<p>Gerrit's own comment count matches ours for every change
(<code>comments_tab</code> = <code>total_comment_count</code>). Every comment is one of four kinds
(<code>comment_kind</code> in <code>comments.csv</code>):</p>
{table(["Kind", "All 4,202 changes", "Primary 3,413 changes"], rows, "num")}
<p>The discussion of every change, with every comment and message, oldest first, is in
<code>data/november/discussions.json.gz</code> ({size:.1f} MB, emails removed).</p>
<pre>python3 scripts/download_all.py        # changes, comments, messages → changes.csv, comments.csv
python3 scripts/download_revisions.py  # files and commit message of every patch set
python3 scripts/export_discussions.py  # discussions.json.gz</pre>"""


def section_clean(changes, variables):
    reasons = variables.excluded.value_counts()
    rows = [(esc(r), num(n)) for r, n in reasons.items()]
    rows.append(("<b>Primary analysis</b>", f"<b>{num(variables.excluded.isna().sum())}</b>"))
    primary = changes[changes.change.isin(variables[variables.excluded.isna()].change)].human_comments
    dist = []
    for k in range(0, 7):
        exact = (primary == k).sum() if k < 6 else (primary >= 6).sum()
        at_least = (primary >= k).sum()
        dist.append(("6+" if k == 6 else k, f"{num(exact)} ({exact / len(primary):.1%})",
                     f"{num(at_least)} ({at_least / len(primary):.1%})"))
    checks = [("10 bot accounts whose name does not look automated", "10 of 10 agree"),
              ("5 changes against the variable table", "5 of 5 correct"),
              ("5 changes against the H4 core-file counts", "5 of 5 correct"),
              ("50 commit messages for H3b (lacks rationale?)", "kappa 0.55 and 0.54, below 0.6: H3b exploratory")]
    return f"""
<h3>Which changes</h3>
<p>Changes not written by people, or not meant to be merged, are left out of the primary
analysis by a fixed rule (by account or title, never by comment count). All 4,202 are used
in a sensitivity run.</p>
{table(["Left out", "Changes"], rows, "num")}
<h3>Which comments</h3>
<p>The outcome is the number of <b>human review comments</b>: written by a person who is not
the change's author. Bot accounts and the author's own replies are not counted. Automated
review (Archon, Zuul linter findings) is added for H1 and H7, as <code>review_comments</code>.
CI status is never an outcome, because a CI failure produces CI status by itself.</p>
<h3>Hand checks of the rules</h3>
{table(["Checked", "Result"], checks)}
<h3>Distribution of human review comments</h3>
<p>The exercise does not define "several", so every analysis is run at 2, 3, 4, 5 and 6+.</p>
{table(["Human comments", "Exactly", "At least"], dist, "num")}
<figure>{image("figures/comment_distribution.png", "Distribution of human review comments, primary changes")}
<figcaption>Primary changes: human review comments per change.</figcaption></figure>
<details><summary>All 4,202 changes, and the unfiltered total</summary>
<figure>{image("figures/comment_distribution_all.png", "Distribution, all changes")}</figure>
<figure>{image("figures/comment_distribution_total.png", "Distribution of all comments, unfiltered")}</figure>
</details>"""


def section_hypotheses():
    rows = [(f"<b>{h}</b>", esc(name), esc(text)) for h, name, text in hypotheses()]
    family = {"holm": "confirmatory (Holm)", "alongside": "reported alongside", "exploratory": "exploratory"}
    plan = [(esc(n), esc(h), f"<code>{esc(x)}</code>", f"<code>{esc(y)}</code>",
             f"<code>{esc(w)}</code>" if w else "all", family[f]) for n, h, x, y, w, f in TESTS]
    return f"""
<p>Written by Veli on 2026-12-18 before any test, copied from DECISIONS.md word for word.
H7 was amended before testing to "changes with a failing Verified/Zuul result get more code
review comments" (outcome <code>review_comments</code>).</p>
{table(["", "Name", "Hypothesis"], rows)}
<h3>How each is tested (the <code>TESTS</code> list in <code>scripts/analyse.py</code>)</h3>
<p>Spearman rank correlation of predictor and outcome. Predictors are coded so that a
<b>positive</b> rho is the direction the hypothesis expects. H5 is a case study, below.</p>
{table(["Test", "Hyp.", "Predictor", "Outcome", "Changes used", "Family"], plan)}"""


def section_results(tests, thresholds, models, h2, sens, groups):
    p = tests[tests.group == "primary"]
    conf = p[p.family == "holm"]
    rows = []
    for _, r in p.iterrows():
        sig = (r.p_holm if r.family == "holm" else r.p) < 0.05
        means = f"{num(r.mean_yes, 2)} vs {num(r.mean_no, 2)}" if pd.notna(r.get("mean_yes")) else ""
        rows.append((esc(r.test), esc(r.family), num(r.changes), f"{r.rho:+.3f}", pval(r.p),
                     pval(r.p_holm) if r.family == "holm" else "", direction(r.rho),
                     "yes" if sig else "no", means))
    # Thresholds: rank-biserial at each threshold, confirmatory tests.
    th = thresholds[(thresholds.group == "primary") & thresholds.test.isin(conf.test)]
    th_rows = [(esc(t),) + tuple(signed(v) for v in g.sort_values("at_least").rank_biserial)
               for t, g in th.groupby("test", sort=False)]
    # Groups: rho of each confirmatory test in each S1/S2 group.
    g = tests[tests.test.isin(conf.test)]
    order = list(dict.fromkeys(tests.group))
    grid = g.pivot(index="test", columns="group", values="rho").reindex(conf.test)[order]
    pv = g.pivot(index="test", columns="group", values="p").reindex(conf.test)[order]
    group_rows = [(esc(t),) + tuple(f'<span class="{"sig" if pv.loc[t, c] < 0.05 else "ns"}">{signed(grid.loc[t, c])}</span>'
                                    for c in order) for t in grid.index]
    # Sensitivity: how many variants keep the direction and significance.
    s = sens[(sens.kind == "spearman") & (sens.variant != "primary")]
    sens_rows = []
    for t, part in s.groupby("test", sort=False):
        lost = part[~part.same_direction | ~part.significant].variant
        sens_rows.append((esc(t), f"{part.same_direction.sum()} of {len(part)}",
                          f"{part.significant.sum()} of {len(part)}", esc(", ".join(lost)) or "–"))
    # Models.
    def model_table(name, outcome):
        m = models[(models.group == "primary") & (models.model == name) & (models.outcome == outcome)
                   & (models.term != "const")]
        out = []
        for term, part in m.groupby("term", sort=False):
            cells = []
            for which in ("any comment (logit)", "how many (truncated NB)"):
                r = part[part.part == which]
                if len(r):
                    r = r.iloc[0]
                    mark = "sig" if r.p < 0.05 else "ns"
                    cells.append(f'<span class="{mark}">{r.estimate:.2f}</span> '
                                 f'<small>({r.low:.2f}–{r.high:.2f})</small>')
                else:
                    cells.append("")
            out.append((f"<code>{esc(term)}</code>",) + tuple(cells))
        n = m.changes.max() if len(m) else 0
        return table(["Term", "Any comment: odds ratio", "How many: rate ratio"], out, "num"), n
    main_review, n_main = model_table("main", "review_comments")
    main_human, _ = model_table("main", "human_comments")
    h4_model, _ = model_table("H4", "human_comments")
    h8_model, _ = model_table("H8", "human_comments")
    h2p = h2[h2.group == "primary"]
    h2_rows = [(esc(r.measure), num(r.n_small), num(r.n_medium), num(r.mean_small, 3), num(r.mean_medium, 3),
                pval(r.p) if pd.notna(r.p) else "") for _, r in h2p.iterrows()]
    cg = groups[groups.group == "primary"]
    cg_rows = [(esc(r.comments), num(r.total), num(r.changes_with_any)) for _, r in cg.iterrows()]
    not_fitted = models[models.get("note").notna()] if "note" in models else models.iloc[:0]
    nf = "; ".join(f"{r.model} ({r.outcome}) in {r.group}" for _, r in not_fitted.iterrows())
    return f"""
<h3>Primary tests (3,413 changes)</h3>
<p>Holm correction over the 7 confirmatory tests. "Means" are the outcome's mean when the
predictor is true vs false.</p>
{table(["Test", "Family", "Changes", "rho", "p", "Holm p", "Direction", "p &lt; 0.05", "Means (yes vs no)"], rows, "num")}
<figure class="chart">{rho_chart(p[p.family != "alongside"][["test", "rho", "changes"]])}
<figcaption>Spearman rho of the confirmatory and exploratory tests. Right of 0: as
hypothesised; left: opposite.</figcaption></figure>

<h3>At each threshold of "several" (descriptive)</h3>
<p>Rank-biserial correlation between changes with at least <i>k</i> comments and the rest:
positive means the predictor is higher among changes with several comments.</p>
{table(["Test", "≥2", "≥3", "≥4", "≥5", "6+"], th_rows, "num")}

<h3>The same tests in each group (S1, S2)</h3>
<p>Bold: p &lt; 0.05 within the group (no correction; groups are descriptive).</p>
{table(["Test"] + [esc(c) for c in order], group_rows, "num")}

<h3>Sensitivity analyses</h3>
<p>From <code>results/sensitivity.csv</code>: all 4,202 changes, final patch set, inline
comments only, without CI commands, YAML as code, master/main only, H4 with any file, and the
groups above.</p>
{table(["Test", "Same direction", "p &lt; 0.05", "Variants where direction or significance is lost"], sens_rows, "num wraplast")}

<h3>Main model: all predictors together</h3>
<p>Hurdle model on {num(n_main)} changes: a logit for whether a change gets any comment, then a
zero-truncated negative binomial for how many, among changes with at least one. Standard
errors clustered by project. Above 1 raises, below 1 lowers; bold: p &lt; 0.05; 95% range in
brackets. <code>alpha</code> is the dispersion of the count part.</p>
<details open><summary>Outcome: review comments (H1, H7)</summary>{main_review}</details>
<details><summary>Outcome: human comments (H3, H6)</summary>{main_human}</details>
<details><summary>H4 model (changes with code files in the 46 projects)</summary>{h4_model}</details>
<details><summary>H8 model (changes with a first human review)</summary>{h8_model}</details>
<p class="note">Models that could not be fitted in a group: {esc(nf) or "none"}.</p>

<h3>H2: very small against medium changes (exploratory)</h3>
{table(["Measure", "Very small", "Medium", "Mean, very small", "Mean, medium", "p"], h2_rows, "num")}

<h3>Comments by group (D2)</h3>
<p>AI-marked text posted from human accounts stays in the human count; it is a lower bound,
because AI text without a marker cannot be found.</p>
{table(["Comments", "Total", "Changes with any"], cg_rows, "num")}"""


CSS = """
:root{color-scheme:light;--surface:#fff;--panel:#f6f6f4;--text:#191919;--muted:#666;--line:#e2e2de;
--series:#257de0;--yes:#006c10;--no:#b42b2c;--code:#f0f0ec}
@media (prefers-color-scheme:dark){:root{color-scheme:dark;--surface:#191919;--panel:#222;--text:#efefef;
--muted:#9c9c9c;--line:#333;--series:#338ced;--yes:#0aac23;--no:#eb6263;--code:#2a2a2a}}
*{box-sizing:border-box}body{margin:0;font:15px/1.55 system-ui,-apple-system,Segoe UI,sans-serif;
background:var(--surface);color:var(--text)}
header{padding:28px 32px 8px;max-width:1100px;margin:auto}h1{font-size:26px;margin:0 0 4px}
header p{color:var(--muted);margin:0}
nav{position:sticky;top:0;background:var(--surface);border-bottom:1px solid var(--line);z-index:2}
nav div{max-width:1100px;margin:auto;padding:8px 32px;display:flex;gap:18px;flex-wrap:wrap}
nav a{color:var(--muted);text-decoration:none;font-size:14px}nav a:hover{color:var(--text)}
main{max-width:1100px;margin:auto;padding:0 32px 60px}
section{padding-top:28px;border-bottom:1px solid var(--line);padding-bottom:20px}
h2{font-size:20px;margin:0 0 6px}h2 small{color:var(--muted);font-weight:normal;font-size:14px}
h3{font-size:16px;margin:24px 0 6px}
.scroll{overflow-x:auto}table{border-collapse:collapse;margin:8px 0 12px;font-size:14px}
th,td{padding:5px 10px;border-bottom:1px solid var(--line);text-align:left;vertical-align:top}
th{font-weight:600;color:var(--muted);font-size:13px}
table.num td:not(:first-child){font-variant-numeric:tabular-nums;white-space:nowrap}
table.wraplast td:last-child{white-space:normal}
code,pre{background:var(--code);border-radius:4px;font-size:13px}code{padding:1px 4px}
pre{padding:10px 12px;overflow-x:auto}
.tiles{display:flex;gap:12px;flex-wrap:wrap;margin:12px 0}
.tiles div{background:var(--panel);border-radius:8px;padding:10px 16px;color:var(--muted);font-size:13px}
.tiles span{display:block;font-size:22px;font-weight:600;color:var(--text);font-variant-numeric:tabular-nums}
figure{margin:12px 0}figure img{max-width:100%;border:1px solid var(--line);border-radius:6px;background:#fff}
figcaption{color:var(--muted);font-size:13px}
.yes{color:var(--yes);font-weight:600}.no{color:var(--no);font-weight:600}
.sig{font-weight:700}.ns{color:var(--muted)}small{color:var(--muted)}
details{margin:8px 0}summary{cursor:pointer;font-weight:600}
.note{color:var(--muted);font-size:13px}.pending{background:var(--panel);border-radius:8px;padding:12px 16px}
.chart svg{width:100%;max-width:720px}.chart .label,.chart .value,.chart .tick{fill:var(--text);font-size:12px}
.chart .tick{fill:var(--muted)}.chart .grid{stroke:var(--line)}.chart .zero{stroke:var(--muted);stroke-width:1.5}
.chart rect{fill:var(--series)}.chart .hit{fill:transparent}.chart .bar:hover rect:not(.hit){opacity:.8}
"""


def main():
    changes = pd.read_csv(DATA / "changes.csv")
    variables = pd.read_csv(DATA / "variables.csv")
    tests = pd.read_csv(RESULTS / "tests.csv")
    thresholds = pd.read_csv(RESULTS / "thresholds.csv")
    models = pd.read_csv(RESULTS / "models.csv")
    h2 = pd.read_csv(RESULTS / "h2.csv")
    sens = pd.read_csv(RESULTS / "sensitivity.csv")
    groups = pd.read_csv(RESULTS / "comment_groups.csv")
    sections = [
        ("collect", "1. Collect", "Download closed changes from OpenDev", section_collect(changes, variables)),
        ("clean", "2. Clean and visualise", "Which changes and comments count", section_clean(changes, variables)),
        ("hypotheses", "3. Hypotheses", "Why do some changes get several comments?", section_hypotheses()),
        ("results", "4. Evaluate", "Tests, models and robustness",
         section_results(tests, thresholds, models, h2, sens, groups)),
        ("cases", "5. Cases", "A few specific changes",
         '<p class="pending">Not done yet: typical cases and counterexamples for each hypothesis, '
         'and the 20 bot comments for H5, judged by the definition written in '
         '<code>docs/analysis_plan.md</code> before reading any case.</p>'),
        ("report", "6. Report", "Reasoning, hypotheses and findings",
         '<p class="pending">Not written yet.</p>'),
    ]
    nav = "".join(f'<a href="#{i}">{esc(t)}</a>' for i, t, _, _ in sections)
    body = "".join(f'<section id="{i}"><h2>{esc(t)} <small>{esc(sub)}</small></h2>{content}</section>'
                   for i, t, sub, content in sections)
    PAGE.write_text(f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Why do some OpenDev changes get several review comments?</title><style>{CSS}</style></head>
<body><header><h1>Why do some OpenDev changes get several review comments?</h1>
<p>Changes closed on <a href="{GERRIT}">review.opendev.org</a> in November 2026. Generated by
<code>scripts/make_results_page.py</code> from <code>data/november/</code> and <code>results/</code>.</p></header>
<nav><div>{nav}</div></nav><main>{body}</main></body></html>
""", encoding="utf-8")
    print(f"Wrote {PAGE} ({PAGE.stat().st_size / 1e6:.1f} MB)")


if __name__ == "__main__":
    main()
