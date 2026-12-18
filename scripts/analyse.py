#!/usr/bin/env python3
"""Test the hypotheses on the primary changes, as fixed in DECISIONS.md.

Reads data/november/{changes,variables,core_files,comments}.csv and writes to results/:
  tests.csv       one Spearman test per line of TESTS, with Holm for the confirmatory family
  thresholds.csv  the same predictors at 2, 3, 4, 5 and 6+ comments (descriptive)
  model_*.csv     the hurdle model (logit for any comment, zero-truncated NB for how many)
  h2.csv          comment density of very small against medium changes (exploratory)

Run from the repository root: .venv/bin/python scripts/analyse.py
"""
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy.stats import mannwhitneyu, spearmanr
from statsmodels.discrete.truncated_model import TruncatedLFNegativeBinomialP
from statsmodels.stats.multitest import multipletests

DATA = Path("data/november")
OUT = Path("results")
THRESHOLDS = [2, 3, 4, 5, 6]


def load(primary_only=True):
    changes = pd.read_csv(DATA / "changes.csv")
    variables = pd.read_csv(DATA / "variables.csv")
    core = pd.read_csv(DATA / "core_files.csv")
    comments = pd.read_csv(DATA / "comments.csv", usecols=["change", "kind", "comment_kind", "not_review"])
    counts = ["review_comments", "human_comments", "automated_review"]
    d = variables.merge(changes[["change"] + counts], on="change").merge(core, on=["change", "project"], how="left")
    # H7 without CI commands (Veli: "yes report h7 without recheck").
    ci = comments[(comments.comment_kind == "human_review") & (comments.not_review == "ci_command")]
    d["ci_commands"] = d.change.map(ci.change.value_counts()).fillna(0).astype(int)
    d["review_no_ci"] = d.review_comments - d.ci_commands
    d["human_no_ci"] = d.human_comments - d.ci_commands
    # Predictors in the direction each hypothesis expects to raise the count.
    d["no_test_first"] = ~d.has_test_first
    d["automated_per_ps"] = d.automated_review / d.patch_sets  # H3 decision: per patch set
    # Inline comments only (G2 sensitivity).
    inline = comments[comments.kind == "inline"]
    for name, kinds in (("inline_review", ["human_review", "automated_review"]),
                        ("inline_human", ["human_review"]), ("inline_automated", ["automated_review"])):
        counts = inline[inline.comment_kind.isin(kinds)].change.value_counts()
        d[name] = d.change.map(counts).fillna(0).astype(int)
    d["log_lines"] = np.log1p(d.lines_first)
    d["log_files"] = np.log1p(d.files_first)
    return d[d.excluded.isna()].copy() if primary_only else d


# Each test: name, hypothesis, predictor, outcome, which changes, family.
# "holm" = confirmatory family M3 (7 tests); "exploratory" = uncorrected.
CODE = "~no_code_first"
TESTS = [
    ("H1 lines", "H1", "lines_first", "review_comments", None, "holm"),
    ("H1 files", "H1", "files_first", "review_comments", None, "holm"),
    ("H3a human", "H3a", "no_test_first", "human_comments", CODE, "holm"),
    ("H3a bot", "H3a", "no_test_first", "automated_per_ps", CODE, "holm"),
    ("H4", "H4", "core_share", "human_comments", "files > 0", "holm"),
    ("H6", "H6", "newcomer_project", "human_comments", None, "holm"),
    ("H7", "H7", "zuul_failed_any", "review_comments", None, "holm"),
    # Reported alongside (R3): the human count for H1 and H7.
    ("H1 lines, human", "H1", "lines_first", "human_comments", None, "alongside"),
    ("H1 files, human", "H1", "files_first", "human_comments", None, "alongside"),
    ("H7, human", "H7", "zuul_failed_any", "human_comments", None, "alongside"),
    ("H7 without CI commands", "H7", "zuul_failed_any", "review_no_ci", None, "alongside"),
    ("H7 without CI commands, human", "H7", "zuul_failed_any", "human_no_ci", None, "alongside"),
    ("H6 OpenDev-wide", "H6", "newcomer_opendev", "human_comments", None, "alongside"),
    ("H4 touches any core", "H4", "touches_core", "human_comments", "files > 0", "alongside"),
    # Exploratory, uncorrected (G4, M3).
    ("H3b human", "H3b", "short_no_rationale", "human_comments", None, "exploratory"),
    ("H3b bot", "H3b", "short_no_rationale", "automated_per_ps", None, "exploratory"),
    ("H3b subject-only, human", "H3b", "subject_only_no_link", "human_comments", None, "exploratory"),
    ("H3b subject-only, bot", "H3b", "subject_only_no_link", "automated_per_ps", None, "exploratory"),
    ("H8", "H8", "hours_to_first_review", "human_comments", "hours_to_first_review.notna()", "exploratory"),
    ("H8 first round", "H8", "hours_to_first_review", "first_round_human_comments",
     "hours_to_first_review.notna()", "exploratory"),
]


def subset(d, where):
    return d if where is None else d.query(where)


def spearman_tests(d, tests=TESTS):
    rows = []
    for name, hyp, x, y, where, family in tests:
        s = subset(d, where)
        rho, p = spearmanr(s[x].astype(float), s[y])
        row = {"test": name, "hypothesis": hyp, "predictor": x, "outcome": y,
               "changes": len(s), "rho": round(rho, 3), "p": p, "family": family}
        if s[x].dtype == bool:  # medians and means of the outcome in both groups
            for label, part in (("yes", s[s[x]]), ("no", s[~s[x]])):
                row[f"n_{label}"] = len(part)
                row[f"median_{label}"] = part[y].median()
                row[f"mean_{label}"] = round(part[y].mean(), 2)
        rows.append(row)
    t = pd.DataFrame(rows)
    holm = t.family == "holm"
    t.loc[holm, "p_holm"] = multipletests(t.loc[holm, "p"], method="holm")[1]
    return t


def rank_biserial(a, b):
    """Positive when values in a tend to be larger than in b."""
    u = mannwhitneyu(a, b).statistic
    return 2 * u / (len(a) * len(b)) - 1


def threshold_tables(d):
    rows = []
    for name, hyp, x, y, where, family in TESTS:
        s = subset(d, where)
        if y == "automated_per_ps":
            continue  # a rate per patch set: thresholds 2-6 are for comment counts
        for k in THRESHOLDS:
            hi, lo = s[s[y] >= k], s[s[y] < k]
            row = {"test": name, "outcome": y, "at_least": k, "n_at_least": len(hi), "n_below": len(lo)}
            if s[x].dtype == bool:
                row["share_at_least"] = round(hi[x].mean(), 3)
                row["share_below"] = round(lo[x].mean(), 3)
            else:
                row["median_at_least"] = hi[x].median()
                row["median_below"] = lo[x].median()
            row["rank_biserial"] = round(rank_biserial(hi[x].astype(float), lo[x].astype(float)), 3)
            rows.append(row)
    return pd.DataFrame(rows)


MODEL = ["log_lines", "log_files", "has_test_first", "no_code_first", "short_no_rationale",
         "newcomer_project", "zuul_failed_any", "branch_main"]


def hurdle(d, outcome, predictors, cluster=True):
    """Logit for any comment, then zero-truncated NB for how many; SEs clustered by project."""
    X = sm.add_constant(d[predictors].astype(float))
    y = d[outcome].to_numpy()
    groups = pd.factorize(d.project)[0]
    pos = y > 0
    cov = lambda g: {"cov_type": "cluster", "cov_kwds": {"groups": g}} if cluster else {}
    logit = sm.Logit((y > 0).astype(int), X).fit(disp=0, **cov(groups))
    count = TruncatedLFNegativeBinomialP(y[pos], X[pos], truncation=0).fit(
        disp=0, maxiter=1000, **cov(groups[pos]))
    for part, fit in (("logit", logit), ("count", count)):
        if not fit.mle_retvals["converged"]:
            raise SystemExit(f"The {part} part did not converge for {outcome}")
    rows = []
    for part, fit in (("any comment (logit)", logit), ("how many (truncated NB)", count)):
        ci = fit.conf_int()
        for term in fit.params.index:
            rows.append({"outcome": outcome, "part": part, "term": term,
                         "ratio": round(np.exp(fit.params[term]), 3),
                         "low": round(np.exp(ci.loc[term, 0]), 3),
                         "high": round(np.exp(ci.loc[term, 1]), 3),
                         "p": fit.pvalues[term], "changes": int(fit.nobs)})
    return pd.DataFrame(rows)


def h2(d):
    """Very small (lowest 25% of lines) against medium (middle 50%); 0-line changes left out."""
    s = d[d.lines_first > 0].copy()
    q1, q3 = s.lines_first.quantile([0.25, 0.75])
    s["size"] = np.where(s.lines_first <= q1, "very small",
                         np.where(s.lines_first <= q3, "medium", "large"))
    s["density"] = s.human_comments / s.lines_first
    small, medium = s[s["size"] == "very small"], s[s["size"] == "medium"]
    rows = []
    for measure in ("density", "human_comments"):
        rows.append({"measure": measure, "very_small_lines": f"1-{q1:g}",
                     "medium_lines": f"{q1:g}-{q3:g}",
                     "n_small": len(small), "n_medium": len(medium),
                     "median_small": small[measure].median(), "median_medium": medium[measure].median(),
                     "mean_small": round(small[measure].mean(), 4), "mean_medium": round(medium[measure].mean(), 4),
                     "rank_biserial": round(rank_biserial(small[measure], medium[measure]), 3),
                     "p": mannwhitneyu(small[measure], medium[measure]).pvalue})
    rows.append({"measure": "share with >= 1 human comment", "n_small": len(small), "n_medium": len(medium),
                 "mean_small": round((small.human_comments > 0).mean(), 3),
                 "mean_medium": round((medium.human_comments > 0).mean(), 3)})
    return pd.DataFrame(rows), len(d) - len(s)


def main():
    d = load()
    OUT.mkdir(exist_ok=True)

    tests = spearman_tests(d)
    tests.to_csv(OUT / "tests.csv", index=False)
    threshold_tables(d).to_csv(OUT / "thresholds.csv", index=False)
    # M1: the main model twice, once per outcome.
    for outcome in ("review_comments", "human_comments"):
        hurdle(d, outcome, MODEL).to_csv(OUT / f"model_{outcome}.csv", index=False)
    # H8: time to first review with size as control, on changes with a first review.
    r = d[d.hours_to_first_review.notna()].copy()
    r["log_hours"] = np.log1p(r.hours_to_first_review)
    hurdle(r, "human_comments", ["log_hours", "log_lines", "log_files", "branch_main"]).to_csv(
        OUT / "model_h8.csv", index=False)
    h2_table, zero_lines = h2(d)
    h2_table.to_csv(OUT / "h2.csv", index=False)

    pd.set_option("display.width", 200)
    print(f"{len(d)} primary changes; H8 uses {len(r)}, H2 leaves out {zero_lines} with 0 lines")
    print(tests[["test", "changes", "rho", "p", "p_holm", "family"]].to_string(index=False))


if __name__ == "__main__":
    main()
