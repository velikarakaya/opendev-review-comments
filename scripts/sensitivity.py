#!/usr/bin/env python3
"""Repeat the confirmatory tests under each sensitivity analysis fixed in DECISIONS.md.

Writes results/sensitivity.csv: one row per variant and test (or model term), with the
primary estimate next to it, whether the direction is the same, and whether p < 0.05.

Each variant is the primary data with one thing changed: a subset of changes, or one
column swapped for another. The groups of S1 and S2 are in analyse.py, for every table.
Run from the repository root:
  .venv/bin/python scripts/sensitivity.py
"""
import numpy as np
import pandas as pd
import statsmodels.api as sm

from analyse import COUNT, MODEL, OUT, TESTS, hurdle, load, spearman_tests

CONFIRMATORY = [t for t in TESTS if t[4] == "holm"]


def only(hypothesis):
    return [t for t in CONFIRMATORY if t[1] == hypothesis]


def swap(d, **columns):
    """A copy of d where each named column takes the values of another column."""
    d = d.copy()
    for target, source in columns.items():
        d[target] = d[source]
    return d


def variants(d):
    """(name, decision, data, tests) for every Spearman sensitivity run."""
    yield "primary", "", d, CONFIRMATORY
    yield "without bots, AI agent and DNM (3,413)", "D03", d[d.excluded.isna()], CONFIRMATORY
    final = swap(d, lines_first="lines_final", files_first="files_final",
                 no_test_first="no_test_final", no_code_first="no_code_final")
    yield "final patch set", "H1, Q6", final, CONFIRMATORY
    yield "inline comments only", "G2", swap(d, **{COUNT: "comments_inline"}), CONFIRMATORY
    yield "including CI commands", "G1, R1", swap(d, **{COUNT: "comments_with_ci"}), CONFIRMATORY
    yield "people only, no AI reviewers", "D06", swap(d, **{COUNT: "comments_people"}), CONFIRMATORY
    yield "with linters and author replies", "D06", swap(d, **{COUNT: "comments_bots_author"}), CONFIRMATORY
    yield "master/main only", "Q11", d[d.branch_main], CONFIRMATORY
    yield "YAML as code", "section 7", swap(d, no_code_first="no_code_first_yaml_as_code"), only("H3a")
    yield "H4 any file", "K3", swap(d, core_share="core_share_any", files="files_any"), only("H4")
    yield "H4 touches any core file", "H4", swap(d, core_share="touches_core"), only("H4")
    yield "H6 OpenDev-wide", "H6", swap(d, newcomer_project="newcomer_opendev"), only("H6")
    yield "H7 failed on final patch set", "H7", swap(d, zuul_failed_any="zuul_failed_final"), only("H7")


def plain_nb(d, predictors):
    """Negative binomial on the full count (Q9 sensitivity), SEs clustered by project."""
    X = sm.add_constant(d[predictors].astype(float))
    fit = sm.NegativeBinomial(d[COUNT].to_numpy(), X).fit(
        disp=0, maxiter=1000, cov_type="cluster", cov_kwds={"groups": pd.factorize(d.project)[0]})
    if not fit.mle_retvals["converged"]:
        raise SystemExit("Plain NB did not converge")
    return pd.DataFrame([{"part": "count (plain NB)", "term": term,
                          "estimate": round(np.exp(fit.params[term]), 3), "p": fit.pvalues[term],
                          "changes": int(fit.nobs)} for term in predictors])


def model_rows(d):
    """The main model terms under each model sensitivity, next to the primary hurdle."""
    primary = hurdle(d, COUNT, MODEL)
    # Q7: project fixed effects on the 46 projects (those in core_files.csv), no clustering.
    # A project whose changes all have 0, or all have 1+, comments has no estimable term
    # (perfect separation); such projects are left out, as in conditional fixed effects.
    big = d[d.files.notna()]
    mixed = big.groupby("project")[COUNT].transform(lambda y: (y > 0).any() and (y == 0).any())
    fe = big[mixed]
    dummies = pd.get_dummies(fe.project, prefix="p", drop_first=True, dtype=float)
    runs = [("plain negative binomial", "Q9", plain_nb(d, MODEL))]
    # H7 control (decided 2026-12-20): hold the number of patch sets and the time open fixed.
    # Both are partly caused by the comments themselves, so this asks whether the H7
    # association is explained by longer reviews; it is not an estimate of a causal effect.
    held = d.assign(log_patch_sets=np.log1p(d.patch_sets), log_days_open=np.log1p(d.days_open))
    runs.append(("H7 control: patch sets and time open held fixed", "H7 control",
                 hurdle(held, COUNT, MODEL + ["log_patch_sets", "log_days_open"])))
    # The two Spearman subsets where H1 and H3a shrink most, refitted as hurdle models
    # (decided 2026-12-20, after a review): do the model conclusions hold without the
    # automated sub-ecosystems (bots, the AI agent) and without the AI reviewers' comments?
    runs.append(("without bots, AI agent and DNM (3,413)", "D03", hurdle(d[d.excluded.isna()], COUNT, MODEL)))
    runs.append(("people only, no AI reviewers", "D06",
                 hurdle(swap(d, **{COUNT: "comments_people"}), COUNT, MODEL)))
    rows = []
    name = f"project fixed effects, {fe.project.nunique()} of 46 projects"
    try:
        runs.append((name, "Q7", hurdle(pd.concat([fe, dummies], axis=1), COUNT,
                                        MODEL + list(dummies.columns), cluster=False)))
    except ValueError as error:  # reported as not fitted, like the models in analyse.py
        rows.append({"variant": name, "decision": "Q7", "kind": "model", "test": f"not fitted: {error}",
                     "changes": len(fe)})
    for name, decision, result in runs:
        for _, r in result[result.term.isin(MODEL)].iterrows():
            # The plain NB's single count is set next to the hurdle's count part, a different
            # quantity: compare the direction, not the size.
            part = "how many (truncated NB)" if r.part == "count (plain NB)" else r.part
            base = primary[(primary.term == r.term) & (primary.part == part)].iloc[0]
            rows.append({"variant": name, "decision": decision, "kind": "model",
                         "test": f"{r.term} ({r.part})", "changes": r.changes,
                         "estimate": r.estimate, "p": r.p, "primary_estimate": base.estimate,
                         "same_direction": np.sign(np.log(r.estimate)) == np.sign(np.log(base.estimate)),
                         "significant": r.p < 0.05, "primary_significant": base.p < 0.05})
    return rows


def main():
    d = load()
    primary = spearman_tests(d, CONFIRMATORY).set_index("test")
    rows = []
    for name, decision, data, tests in variants(d):
        for _, r in spearman_tests(data, tests).iterrows():
            base = primary.loc[r.test]
            rows.append({"variant": name, "decision": decision, "kind": "spearman",
                         "test": r.test, "changes": r.changes, "estimate": r.rho, "p": r.p,
                         "primary_estimate": base.rho,
                         "same_direction": np.sign(r.rho) == np.sign(base.rho),
                         "significant": r.p < 0.05, "primary_significant": base.p < 0.05})
    rows += model_rows(d)
    table = pd.DataFrame(rows)
    table.to_csv(OUT / "sensitivity.csv", index=False)

    spear = table[(table.kind == "spearman") & (table.variant != "primary")]
    changed = spear[~spear.same_direction | (spear.significant != spear.primary_significant)]
    pd.set_option("display.width", 200)
    print(f"{len(table)} rows in {OUT / 'sensitivity.csv'}")
    print("Spearman runs that change direction or significance:")
    print(changed[["variant", "test", "changes", "estimate", "p", "primary_estimate"]].to_string(index=False))


if __name__ == "__main__":
    main()
