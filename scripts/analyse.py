#!/usr/bin/env python3
"""Test the hypotheses, as fixed in DECISIONS.md.

The count is `comments`: comments by reviewers who are not the author, people (D06, as in
Thongtanunam et al., EMSE 2017) and AI code reviewers (Archon, teim-ci; added 2026-12-20).
Not counted: linters, the author's replies, CI build results and CI commands such as
"recheck". People only, and with linters and author replies, are sensitivity checks.

Every table is made for the primary changes and again for each group of S1 and S2
(merged, abandoned, open <=30, 31-365 and >365 days), in a `group` column. Writes:
  results/tests.csv           one Spearman test per hypothesis; Holm over the 6
                              confirmatory tests, for the primary group only
  results/thresholds.csv      each predictor at each cut-off of "several" (descriptive)
  results/models.csv          hurdle models: logit for any comment, then zero-truncated
                              negative binomial for how many, SEs clustered by project
  results/h2.csv              comment density of very small against medium changes
  results/comment_groups.csv  the review comments counted, and the CI comments not counted

Run from the repository root: .venv/bin/python scripts/analyse.py
"""
import re
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy.stats import mannwhitneyu, spearmanr
from statsmodels.discrete.truncated_model import TruncatedLFNegativeBinomialP
from statsmodels.stats.multitest import multipletests

DATA = Path("data/november")
OUT = Path("results")
# "Several" (decided 2026-12-18): more comments than the median report, the top quarter,
# the top tenth and the top 5% of the primary reports. See several_cutoffs().
PERCENTILES = [("above the median", 50), ("top quarter", 75), ("top tenth", 90), ("top 5%", 95)]
COUNT, HUMAN = "comments", "human_comments"
COUNTED = ["human_review", "ai_review"]  # D06: people and AI code reviewers, not the author; see comment_rules.py

# S1 and S2: every table for all primary changes, then for each group.
GROUPS = [
    ("primary", None),
    ("merged", "status == 'MERGED'"),
    ("abandoned", "status == 'ABANDONED'"),
    ("open <=30 days", "age_group == '<=30'"),
    ("open 31-365 days", "age_group == '31-365'"),
    ("open >365 days", "age_group == '>365'"),
]


def load():
    changes = pd.read_csv(DATA / "changes.csv")
    variables = pd.read_csv(DATA / "variables.csv")
    core = pd.read_csv(DATA / "core_files.csv")
    comments = pd.read_csv(DATA / "comments.csv", usecols=["change", "kind", "comment_kind", "not_review", "by_author"])
    counts = [COUNT, "comments_people", "ai_review", "comments_bots_author", "ci_commands", "ci_status"]
    d = variables.merge(changes[["change"] + counts], on="change").merge(core, on=["change", "project"], how="left")

    def per_change(rows):
        return d.change.map(rows.change.value_counts()).fillna(0).astype(int)

    # Sensitivity: including CI commands ("recheck", "run-...") typed by reviewers or authors.
    commands = comments[comments.comment_kind == "ci_command"]
    d["comments_with_ci"] = d[COUNT] + per_change(commands[~commands.by_author])
    # The count the 16 cases were drawn on (D29): bots, author replies and every CI command.
    d["comments_as_drawn"] = d.comments_bots_author + per_change(commands)
    # Sensitivity (G2): inline comments only.
    d["comments_inline"] = per_change(comments[(comments.kind == "inline") & comments.comment_kind.isin(COUNTED)])
    # Predictors in the direction each hypothesis expects to raise the count.
    d["no_test_first"] = ~d.has_test_first
    d["no_test_final"] = ~d.has_test_final
    d["log_lines"] = np.log1p(d.lines_first)
    d["log_files"] = np.log1p(d.files_first)
    d["log_hours"] = np.log1p(d.hours_to_first_review)
    # E2 (exploratory, after the first results): design specification projects.
    d["spec_project"] = d.project.str.endswith("-specs")
    # D03 (changed 2026-12-19): all 4,202 reports are the main analysis. `excluded` names the
    # release and proposal bots, the AI agent and DNM, left out only in a sensitivity check.
    return d


# Each test: name, hypothesis, predictor, which changes, family.
# "holm" = the 6 confirmatory tests; "exploratory" = uncorrected (G4).
CODE = "~no_code_first"
REVIEWED = "hours_to_first_review.notna()"
TESTS = [
    ("H1 lines", "H1", "lines_first", None, "holm"),
    ("H1 files", "H1", "files_first", None, "holm"),
    ("H3a no test file", "H3a", "no_test_first", CODE, "holm"),
    ("H4 core files", "H4", "core_share", "files > 0", "holm"),
    ("H6 newcomer", "H6", "newcomer_project", None, "holm"),
    ("H7 CI failure", "H7", "zuul_failed_any", None, "holm"),
    ("H3b short message", "H3b", "short_no_rationale", None, "exploratory"),
    ("H3b subject only", "H3b", "subject_only_no_link", None, "exploratory"),
    ("H8 wait for review", "H8", "hours_to_first_review", REVIEWED, "exploratory"),
    # Added after the first results (2026-12-19), from a comparison with another version:
    ("E1 lines added", "E1", "added_first", None, "exploratory"),
    ("E1 lines deleted", "E1", "deleted_first", None, "exploratory"),
    ("E2 spec project", "E2", "spec_project", None, "exploratory"),
]

MODEL = ["log_lines", "log_files", "has_test_first", "no_code_first", "short_no_rationale",
         "newcomer_project", "zuul_failed_any", "branch_main"]
H8_MODEL = ["log_hours", "log_lines", "log_files", "branch_main"]
# Q8: the main model, H4 on the 46 projects, H8 on reviewed changes. H4 changes all have
# code files, so no_code_first is constant there and left out.
MODELS = [
    ("main", MODEL, None),
    ("H4", [m for m in MODEL if m != "no_code_first"] + ["core_share"], "files > 0"),
    ("H8", H8_MODEL, REVIEWED),
]


# H7 as amended before testing (DECISIONS.md, "H7 amended"); the original stays in point 5.
AMENDED = {"H7": "changes with a failing Verified/Zuul result get more code review comments."}

# Plain-English hypothesis statements aligned with the latest decisions (D06: reviewer comments
# by people and AI code reviewers since 2026-12-20; no bots/author replies/recheck; H3 single
# count; H7 directional). The verbatim pre-registered wording remains preserved in DECISIONS.md section 5.
CURRENT_HYPOTHESES = {
    "H1": "Changes with more lines changed and more files changed get more reviewer comments.",
    "H2": "Very small changes (1–5 lines) have a higher comment density (reviewer comments per changed line) than medium-sized changes (6–127 lines).",
    "H3": "Code changes with no test files in the diff (H3a), or changes with a short commit message lacking rationale and no bug link (H3b, exploratory), get more reviewer comments.",
    "H4": "Changes touching files in the top 10% of 12-month change frequency in their project get more reviewer comments.",
    "H5": "In sampled case studies, ambiguous review-bot line comments are followed by human follow-up questions.",
    "H6": "Authors with fewer than 3 earlier changes in the project get more reviewer comments.",
    "H7": "Changes with a failing Verified/Zuul result get more reviewer comments (excluding CI commands such as 'recheck').",
    "H8": "Longer time from ready-for-review to first human review is associated with more reviewer comments, controlling for size.",
}


def hypotheses():
    """[(id, short name, text)] of H1-H8, word for word from DECISIONS.md point 5."""
    text = Path("DECISIONS.md").read_text(encoding="utf-8")
    block = text.split("## 5. Hypotheses", 1)[1].split("```text", 1)[1].split("```", 1)[0]
    found = re.findall(r"^(H\d) \(([^)]*)\):(.*?)(?=^H\d \(|\Z)", block, re.S | re.M)
    return [(h, name, " ".join(body.split())) for h, name, body in found]


def several_cutoffs(counts):
    """[(name, k)]: a report has several comments if it has k or more, where k is one more
    than the given percentile of the primary reports' counts."""
    return [(name, int(np.floor(np.percentile(counts, p))) + 1) for name, p in PERCENTILES]


def gini(counts):
    """Gini coefficient: 0 when every report gets the same number of comments, near 1 when a
    few reports get all of them."""
    x = np.sort(np.asarray(counts, dtype=float))
    n = len(x)
    return float(((2 * np.arange(1, n + 1) - n - 1) * x).sum() / (n * x.sum()))


def top_share(counts, top):
    """Share of all comments that go to the `top` fraction of reports with the most comments."""
    x = np.sort(np.asarray(counts))[::-1]
    return x[:round(len(x) * top)].sum() / x.sum()


def subset(d, where):
    return d if where is None else d.query(where)


def spearman(x, y):
    return spearmanr(x.astype(float), y) if len(x) > 2 else (np.nan, np.nan)


def spearman_tests(d, tests=TESTS, outcome=COUNT):
    rows = []
    for name, hyp, x, where, family in tests:
        s = subset(d, where)
        rho, p = spearman(s[x], s[outcome])
        row = {"test": name, "hypothesis": hyp, "predictor": x, "family": family, "changes": len(s),
               "rho": round(rho, 3), "p": p}
        if s[x].dtype == bool:  # mean and median count when the predictor is true and false
            for label, part in (("yes", s[s[x]]), ("no", s[~s[x]])):
                row[f"n_{label}"] = len(part)
                row[f"mean_{label}"] = round(part[outcome].mean(), 2)
                row[f"median_{label}"] = part[outcome].median()
        rows.append(row)
    return pd.DataFrame(rows)


def holm(t):
    family = t.family == "holm"
    t.loc[family, "p_holm"] = multipletests(t.loc[family, "p"], method="holm")[1]
    return t


def rank_biserial(a, b):
    """Positive when values in a tend to be larger than in b."""
    if len(a) == 0 or len(b) == 0:
        return np.nan
    return 2 * mannwhitneyu(a, b).statistic / (len(a) * len(b)) - 1


def threshold_tables(d, cutoffs):
    rows = []
    for name, hyp, x, where, family in TESTS:
        s = subset(d, where)
        for label, k in cutoffs:
            hi, lo = s[s[COUNT] >= k], s[s[COUNT] < k]
            row = {"test": name, "several": label, "at_least": k, "n_at_least": len(hi), "n_below": len(lo)}
            if s[x].dtype == bool:
                row["share_at_least"] = round(hi[x].mean(), 3)
                row["share_below"] = round(lo[x].mean(), 3)
            else:
                row["median_at_least"] = hi[x].median()
                row["median_below"] = lo[x].median()
            row["rank_biserial"] = round(rank_biserial(hi[x].astype(float), lo[x].astype(float)), 3)
            rows.append(row)
    return pd.DataFrame(rows)


def hurdle(d, outcome, predictors, cluster=True):
    """Logit for any comment, then zero-truncated NB for how many; SEs clustered by project.

    Coefficients are given as odds ratios (logit) and rate ratios (count part). alpha, the
    dispersion of the count part, is given as estimated: it is not on a log scale.
    """
    X = sm.add_constant(d[predictors].astype(float))
    y = d[outcome].to_numpy()
    groups = pd.factorize(d.project)[0]
    pos = y > 0
    cov = lambda g: {"cov_type": "cluster", "cov_kwds": {"groups": g}} if cluster else {}
    logit = sm.Logit((y > 0).astype(int), X).fit(disp=0, **cov(groups))
    # Start the truncated NB from a plain NB on the same changes: from statsmodels' default
    # start the H4 model ends in NaN; where both converge they give the same estimates.
    start = sm.NegativeBinomial(y[pos], X[pos]).fit(disp=0, maxiter=1000).params.to_numpy()
    count = TruncatedLFNegativeBinomialP(y[pos], X[pos], truncation=0).fit(
        disp=0, maxiter=1000, start_params=start, **cov(groups[pos]))
    for part, fit in (("logit", logit), ("count", count)):
        if not fit.mle_retvals["converged"] or not np.isfinite(fit.llf):
            raise ValueError(f"the {part} part did not converge")
        non_alpha = fit.params.drop(labels=["alpha"], errors="ignore")
        if (non_alpha.abs() > 15).any() or not np.all(np.isfinite(fit.bse)):
            raise ValueError(f"the {part} part had quasi-complete separation")
    rows = []
    for part, fit, measure in (("any comment (logit)", logit, "odds ratio"),
                               ("how many (truncated NB)", count, "rate ratio")):
        ci = fit.conf_int()
        for term in fit.params.index:
            scale = (lambda v: v) if term == "alpha" else np.exp
            rows.append({"outcome": outcome, "part": part, "term": term,
                         "measure": "alpha" if term == "alpha" else measure,
                         "estimate": round(scale(fit.params[term]), 3),
                         "low": round(scale(ci.loc[term, 0]), 3),
                         "high": round(scale(ci.loc[term, 1]), 3),
                         "p": fit.pvalues[term], "changes": int(fit.nobs)})
    return pd.DataFrame(rows)


def models(d, strict):
    """Every model of MODELS. In a group, a model that cannot be fitted is listed with the reason."""
    tables = []
    for name, predictors, where in MODELS:
        s = subset(d, where)
        try:
            t = hurdle(s, COUNT, predictors)
        except (ValueError, np.linalg.LinAlgError) as error:
            if strict:
                raise SystemExit(f"Model {name}: {error}")
            t = pd.DataFrame([{"outcome": COUNT, "note": f"not fitted: {error}", "changes": len(s)}])
        t.insert(0, "model", name)
        tables.append(t)
    return pd.concat(tables, ignore_index=True)


def h2(d):
    """Very small (lowest 25% of lines) against medium (middle 50%); 0-line changes left out.

    The quartiles are taken within the changes analysed (the group, for S1 and S2).
    """
    s = d[d.lines_first > 0].copy()
    q1, q3 = s.lines_first.quantile([0.25, 0.75])
    s["density"] = s[COUNT] / s.lines_first
    small = s[s.lines_first <= q1]
    medium = s[(s.lines_first > q1) & (s.lines_first <= q3)]
    rows = []
    for measure in ("density", COUNT):
        p = mannwhitneyu(small[measure], medium[measure]).pvalue if len(small) and len(medium) else np.nan
        rows.append({"measure": "comments per changed line" if measure == "density" else "comments",
                     # lines are whole numbers: very small is 1..floor(q1), medium the rest up to q3
                     "very_small_lines": f"1-{int(q1)}", "medium_lines": f"{int(q1) + 1}-{int(q3)}",
                     "zero_line_changes_left_out": len(d) - len(s),
                     "n_small": len(small), "n_medium": len(medium),
                     "median_small": small[measure].median(), "median_medium": medium[measure].median(),
                     "mean_small": round(small[measure].mean(), 4), "mean_medium": round(medium[measure].mean(), 4),
                     "rank_biserial": round(rank_biserial(small[measure], medium[measure]), 3), "p": p})
    rows.append({"measure": "share with at least 1 comment", "n_small": len(small), "n_medium": len(medium),
                 "mean_small": round((small[COUNT] > 0).mean(), 3),
                 "mean_medium": round((medium[COUNT] > 0).mean(), 3)})
    return pd.DataFrame(rows)


def comment_groups(d):
    """Review comments (counted, one count: D07) and the CI comments that are not counted."""
    groups = [("review comments by people (counted)", d.comments_people),
              ("review comments by AI code reviewers (counted)", d.ai_review),
              ("linters and author replies (not counted)", d.comments_bots_author - d[COUNT]),
              ("CI commands typed by people (not counted)", d.ci_commands),
              ("CI build results (not counted)", d.ci_status)]
    return pd.DataFrame([{"comments": name, "total": int(c.sum()), "changes_with_any": int((c > 0).sum()),
                          "changes": len(d)} for name, c in groups])


def main():
    data = load()
    cutoffs = several_cutoffs(data[COUNT])  # from the primary reports, used for every group
    OUT.mkdir(exist_ok=True)
    tables = {"tests": [], "thresholds": [], "models": [], "h2": [], "comment_groups": []}
    for group, where in GROUPS:
        d = subset(data, where)
        tests = spearman_tests(d)
        made = {"tests": holm(tests) if group == "primary" else tests,
                "thresholds": threshold_tables(d, cutoffs),
                "models": models(d, strict=group == "primary"),
                "h2": h2(d), "comment_groups": comment_groups(d)}
        for name, table in made.items():
            table.insert(0, "group", group)
            tables[name].append(table)
    for name, parts in tables.items():
        pd.concat(parts, ignore_index=True).to_csv(OUT / f"{name}.csv", index=False)

    pd.set_option("display.width", 200)
    t = pd.concat(tables["tests"])
    print(f"{len(data)} primary changes; tables written to {OUT}/")
    print(t[t.group == "primary"][["test", "changes", "rho", "p", "p_holm", "mean_yes", "mean_no"]]
          .to_string(index=False))
    m = pd.concat(tables["models"])
    if "note" in m:
        print("Models not fitted:")
        print(m[m.note.notna()][["group", "model", "changes", "note"]].to_string(index=False))


if __name__ == "__main__":
    main()
