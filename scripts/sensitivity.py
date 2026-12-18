#!/usr/bin/env python3
"""Repeat the confirmatory tests under each sensitivity analysis fixed in DECISIONS.md.

Writes results/sensitivity.csv: one row per variant and test (or model term), with the
primary estimate next to it, whether the direction is the same, and whether p < 0.05.

Each variant is the primary data with one thing changed: a subset of changes, or one
column swapped for another. Run from the repository root:
  .venv/bin/python scripts/sensitivity.py
"""
import numpy as np
import pandas as pd
import statsmodels.api as sm

from analyse import MODEL, OUT, TESTS, hurdle, load, spearman_tests

# The 7 confirmatory tests (M3). S1 and S2 groups are in analyse.py, for every table.
CONFIRMATORY = [t for t in TESTS if t[5] == "holm"]


def swap(d, **columns):
    """A copy of d where each named column takes the values of another column."""
    d = d.copy()
    for target, source in columns.items():
        d[target] = d[source]
    return d


def variants(d, everything):
    """(name, decision, data, tests) for every Spearman sensitivity run."""
    yield "primary", "", d, CONFIRMATORY
    # S2: merged and abandoned separately.
    for status in ("MERGED", "ABANDONED"):
        yield f"{status.lower()} only", "S2", d[d.status == status], CONFIRMATORY
    # S1: by days open.
    for group in ("<=30", "31-365", ">365"):
        yield f"open {group} days", "S1", d[d.age_group == group], CONFIRMATORY
    # G5: all 4,202 changes, excluded ones included.
    yield "all 4,202 changes", "G5", everything, CONFIRMATORY
    # H1 and Q6: final patch set instead of first (no-code rule stays on the first).
    yield "final patch set", "H1, Q6", swap(d, lines_first="lines_final", files_first="files_final",
                                             no_test_first="no_test_final"), CONFIRMATORY
    # G2: inline comments only.
    yield "inline only", "G2", swap(d, review_comments="inline_review", human_comments="inline_human",
                                     automated_per_ps="inline_automated_per_ps"), CONFIRMATORY
    # G1 after R1: CI commands ("recheck", "run-...") left out of the human count.
    yield "without CI commands", "G1, R1", swap(d, review_comments="review_no_ci",
                                                 human_comments="human_no_ci"), CONFIRMATORY
    # Section 7: YAML counts as code for the H3a subset.
    yield "YAML as code", "section 7", swap(d, no_code_first="no_code_first_yaml_as_code"), \
        [t for t in CONFIRMATORY if t[1] == "H3a"]
    # Q11: only changes targeting master or main.
    yield "master/main only", "Q11", d[d.branch_main], CONFIRMATORY
    # K3: H4 with any file instead of code files.
    yield "H4 any file", "K3", swap(d, core_share="core_share_any", files="files_any"), \
        [t for t in CONFIRMATORY if t[1] == "H4"]


def plain_nb(d, outcome, predictors):
    """Negative binomial on the full count (Q9 sensitivity), SEs clustered by project."""
    X = sm.add_constant(d[predictors].astype(float))
    fit = sm.NegativeBinomial(d[outcome].to_numpy(), X).fit(
        disp=0, maxiter=1000, cov_type="cluster",
        cov_kwds={"groups": pd.factorize(d.project)[0]})
    if not fit.mle_retvals["converged"]:
        raise SystemExit(f"Plain NB did not converge for {outcome}")
    ci = fit.conf_int()
    rows = []
    for term in fit.params.index:
        scale = (lambda v: v) if term == "alpha" else np.exp  # alpha is not on a log scale
        rows.append({"outcome": outcome, "part": "count (plain NB)", "term": term,
                     "measure": "alpha" if term == "alpha" else "rate ratio",
                     "estimate": round(scale(fit.params[term]), 3),
                     "low": round(scale(ci.loc[term, 0]), 3), "high": round(scale(ci.loc[term, 1]), 3),
                     "p": fit.pvalues[term], "changes": int(fit.nobs)})
    return pd.DataFrame(rows)


def model_rows(d):
    """The main model terms under each model sensitivity, next to the primary hurdle."""
    rows = []
    # The 46 projects with 20+ changes among all 4,202: those in core_files.csv (H4).
    big = d[d.files.notna()]
    for outcome in ("review_comments", "human_comments"):
        primary = hurdle(d, outcome, MODEL)
        # A project whose changes all have 0, or all have 1+, comments has no estimable
        # term (perfect separation); such projects are left out, as in conditional FE.
        mixed = big.groupby("project")[outcome].transform(lambda y: (y > 0).any() and (y == 0).any())
        fe = big[mixed]
        dummies = pd.get_dummies(fe.project, prefix="p", drop_first=True, dtype=float)
        fixed = pd.concat([fe, dummies], axis=1)
        runs = [("plain negative binomial", "Q9", plain_nb(d, outcome, MODEL)),
                # Q7: project fixed effects on the 46 projects, no clustering.
                (f"project fixed effects, {fe.project.nunique()} of 46 projects", "Q7",
                 hurdle(fixed, outcome, MODEL + list(dummies.columns), cluster=False))]
        for name, decision, result in runs:
            for _, r in result[result.term.isin(MODEL)].iterrows():
                # The plain NB has one count part; it is set next to the hurdle's count part,
                # which is a different quantity: compare the direction, not the size.
                part = "how many (truncated NB)" if r.part == "count (plain NB)" else r.part
                base = primary[(primary.term == r.term) & (primary.part == part)].iloc[0]
                rows.append({"variant": name, "decision": decision, "kind": "model",
                             "test": f"{r.term} ({r.part})", "outcome": outcome,
                             "changes": r.changes, "estimate": r.estimate, "p": r.p,
                             "primary_estimate": base.estimate,
                             "same_direction": np.sign(np.log(r.estimate)) == np.sign(np.log(base.estimate)),
                             "significant": r.p < 0.05, "primary_significant": base.p < 0.05})
    return rows


def main():
    everything = load(primary_only=False)
    d = everything[everything.excluded.isna()].copy()

    primary = spearman_tests(d, CONFIRMATORY).set_index("test")
    rows = []
    for name, decision, data, tests in variants(d, everything):
        for _, r in spearman_tests(data, tests).iterrows():
            base = primary.loc[r.test]
            rows.append({"variant": name, "decision": decision, "kind": "spearman",
                         "test": r.test, "outcome": r.outcome, "changes": r.changes,
                         "estimate": r.rho, "p": r.p, "primary_estimate": base.rho,
                         "same_direction": np.sign(r.rho) == np.sign(base.rho),
                         "significant": r.p < 0.05, "primary_significant": base.p < 0.05})
    rows += model_rows(d)
    table = pd.DataFrame(rows)
    table.to_csv(OUT / "sensitivity.csv", index=False)

    spear = table[(table.kind == "spearman") & (table.variant != "primary")]
    print(f"{len(table)} rows in {OUT / 'sensitivity.csv'}")
    print("Spearman runs that change direction or significance:")
    changed = spear[~spear.same_direction | (spear.significant != spear.primary_significant)]
    pd.set_option("display.width", 200)
    print(changed[["variant", "test", "changes", "estimate", "p", "primary_estimate"]].to_string(index=False))


if __name__ == "__main__":
    main()
