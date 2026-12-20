# Why Do Some OpenDev Code Review Reports Receive Several Comments?

**Closed Gerrit changes on review.opendev.org, November 2026 (N = 4,202)**

This report is supported by [`APPENDIX.md`](APPENDIX.md), which contains the full tables, sensitivity checks, an exploratory finding on design specifications, all ten case studies and the complete list of limitations. Every analytical decision and its rationale is recorded in [`DECISIONS.md`](DECISIONS.md); a summary of all results is available in [`results/overview.html`](results/overview.html).

## 1. Data and definition of a review comment

A **report** is a Gerrit change. A report is **closed** if it was merged or abandoned between 2026-11-01 and 2026-12-01 UTC. Each closing time was verified individually, because Gerrit's date search filters on the time of the last update rather than on the time of closing.

- **Scope:** 4,202 reports (3,554 merged, 648 abandoned) from 435 projects.
- **Collection:** the Gerrit REST API, on 2026-12-17/18. For every report, the number of downloaded comments matches the count reported by Gerrit.
- **Archive:** all discussions are provided in [`data/november/discussions.json.gz`](data/november/discussions.json.gz).

**Counting rule.** A **review comment** is a comment written by a reviewer other than the report's author: either a person, following the measure of review participation used by Thongtanunam et al. (2017), or an AI code reviewer (Archon, teim-ci). The following items are excluded:
- the author's own replies;
- Zuul linter messages;
- CI commands such as `recheck`, which request a new CI run and contain no assessment of the code (Maipradit et al., 2023);
- CI build results.

Under this rule, 10,024 of the 48,085 written items are counted. Predictors such as change size are measured on **patch set 1**, the version that reviewers saw first, so that they cannot be a consequence of the comments.

## 2. Distribution of review comments

Half of the reports (**50.3%**) receive **no** review comment (median 0, mean 2.39, maximum 261). The distribution is highly concentrated: the **top 5% of reports receive 50% of all comments** (Gini coefficient 0.80). Since the task does not define "several", the figures use a threshold of two or more comments, while the statistical tests use the full count and therefore do not depend on any threshold.

![Review comments per report](figures/comment_distribution.png)

## 3. Hypotheses and method

The hypotheses were **documented before testing**: they were committed to GitHub on 2026-12-18, before the first test was run on that day. The definition of the outcome was subsequently refined after the first results:
- CI commands were excluded (2026-12-19);
- only reviewers other than the author were counted (2026-12-19);
- AI code reviewers were included (2026-12-20).

Each earlier definition is re-examined as a sensitivity check.

Five hypotheses are **confirmatory**, giving six tests because H1 has two measures:
- **H1:** larger changes (more lines or more files changed) receive more review comments.
- **H3a:** code changes that do not add or modify a test file receive more review comments.
- **H4:** changes to a project's most frequently changed files (the top 10% over the preceding 12 months) receive more review comments.
- **H6:** changes by authors who are new to the project (fewer than three earlier changes; Kovalenko & Bacchelli, 2018) receive more review comments.
- **H7:** changes that fail CI receive more review comments.

Four exploratory hypotheses (H2, H3b, H5 and H8) are reported in the appendix.

**Method.** Each hypothesis is tested with a **Spearman rank correlation**, which is appropriate for a highly skewed count, and the six p-values are adjusted with the **Holm** (1979) correction. A **hurdle model** (Zeileis et al., 2008) then estimates all predictors jointly:
- **OR** (odds ratio): the change in the odds that a report receives *any* comment; values above 1 indicate a higher likelihood.
- **RR** (rate ratio): the change in the *number* of comments among reports with at least one; a value of 1.5 indicates 50% more comments.

## 4. Results

| | Verdict | ρ | p_Holm | OR (95% CI) | RR (95% CI) |
|---|---|---:|---:|---|---|
| **H1** lines | Supported | +0.332 | 1 × 10⁻¹⁰⁷ | 1.24 (1.11–1.38) | 1.72 (1.54–1.91) |
| **H1** files | Supported alone, but not when lines are held fixed | +0.235 | 7 × 10⁻⁵³ | 0.90 (0.69–1.16) | 0.82 (0.67–1.01) |
| **H3a** | Opposite direction | −0.192 | 4 × 10⁻²⁶ | 1.05 (0.76–1.44)¹ | 0.67 (0.51–0.90)¹ |
| **H4** | Not robust | −0.055 | 0.022 | 0.84 (0.60–1.18)² | 1.08 (0.82–1.42)² |
| **H6** | Supported | +0.169 | 1 × 10⁻²⁷ | 2.14 (1.55–2.95) | 1.71 (1.36–2.15) |
| **H7** | Supported, but explained by review length | +0.151 | 1 × 10⁻²² | 1.24 (1.01–1.54) | 2.32 (1.83–2.93) |

Size predictors are per log unit. ¹ For "has a test file". ² The H4 model, estimated on the 46 projects for which a list of frequently changed files is available.

- **H1 (supported):** 52% of the largest quarter of reports receive two or more comments, compared with 11% of the smallest quarter. The number of lines changed remains associated with the outcome when all other predictors are held fixed; the number of files adds no information beyond the number of lines.
- **H3a (opposite direction):** reports *with* a test file receive more comments (mean 3.22 vs 1.81), largely because they are larger. When size is held fixed, the difference is not robust.
- **H4 (not robust):** the weak association in the opposite direction disappears in the model and in four of the sensitivity checks.
- **H6 (supported):** 47% of reports by authors new to the project receive two or more comments, compared with 26% of other reports, and the association holds in the model.
- **H7 (supported, but explained by review length):** 40% of reports that failed CI receive two or more comments, compared with 23% of other reports. When the number of patch sets and the time open are also held fixed, the association disappears (RR 1.12, p = 0.30) or reverses (OR 0.74, p = 0.014). Both control variables are partly a consequence of the comments themselves, so this analysis tests an explanation rather than estimating a causal effect.

The verdicts for H1, H3a, H6 and H7 are unchanged in all seven sensitivity checks that repeat the tests, for example when only people's comments are counted or when CI commands are included. Reports on the main branch receive more comments than reports on other branches (RR 4.28).

![Hurdle model estimates, main model and H7 control](figures/models.png)

Blue circles: main model. Orange squares: model with the number of patch sets and the time open held fixed. An interval that does not cross 1 is significant at the 5% level.

**Exploratory finding.** Design specification projects (`*-specs`) account for 0.8% of the reports but receive 9.4% of all comments (median 9 vs 0). This pattern was identified after the first results and therefore requires a separate test (appendix A5).

## 5. Case studies

For each confirmatory hypothesis, two reports were selected by a predefined rule:
- a **supporting** case: the most typical report with two or more comments;
- a **contrasting** case: the report without comments that is closest in size.

All ten reports were examined manually.

1. **Only 2 of the 10 cases support their hypothesis.** In [#1014153](https://review.opendev.org/c/starlingx/stx-puppet/+/1014153) (H1, 332 lines), two reviewers identify substantive defects. In [#1006029](https://review.opendev.org/c/openstack/ovsdbapp/+/1006029) (H6), reviewers explain the intended behaviour to a newcomer.
2. **The comments often concern other matters.** [#1008093](https://review.opendev.org/c/openstack/bifrost/+/1008093) failed CI three times, yet its comments address a checksum and a release note. [#1008969](https://review.opendev.org/c/starlingx/config/+/1008969) has no test file, yet its comments address the design.
3. **Some measures do not capture the intended concept.** [#1013068](https://review.opendev.org/c/openstack/neutron-fwaas/+/1013068) is classified as "code without tests" but only adds type annotations. The author of [#1014162](https://review.opendev.org/c/openstack/aodh/+/1014162) is new to the project but not to OpenDev.
4. **Reports without comments are frequently approved through votes alone or by a single maintainer.** In [#978480](https://review.opendev.org/c/openstack/codegenerator/+/978480), the author approved and merged their own change after a CI failure.

**Reading of the discussions (exploratory; appendix A8).** To examine what reviewers actually write, 40 reports were drawn: the 20 most-discussed reports and 20 random reports with 2–10 comments. The first 30 reports of a shuffled list (17 most-discussed, 13 comparison) were read in order. Each report was labelled with its main topic and with whether reviewers request tests, ask for a rationale, or mention CI. The full discussions are provided in [`reading_discussions.json.gz`](data/november/reading_discussions.json.gz).
- **Design drives the specifications, not the code.** All 5 specification reports are design discussions, compared with 3 of the 12 long code reports. Correctness is the most frequent main topic (12 of 30), and the AI reviewers' comments mostly concern correctness.
- **H3a:** among code reports, reviewers requested tests in 5 of 11 reports without a test file and in 8 of 14 with one. The direction matches the opposite result in §4, but the difference is small (25 reports).
- **H3b:** reviewers asked for a rationale in 5 of 8 reports with a short message and in 13 of 22 others; no difference is apparent.
- **H7:** reviewers mention CI in 5 of the 20 reports where CI failed and in 1 of the 10 where it did not. In 15 of the 20 failed reports the failure is not discussed, which suggests that CI failure marks longer reviews rather than additional discussion.

## 6. Conclusion and limitations

In OpenDev in November 2026, **larger changes** and **changes by authors new to the project** receive more review comments, and both associations hold when the other predictors are held fixed. **CI failure** is associated with more comments only because such reports remain open longer and go through more patch sets. Missing tests and changes to frequently changed files are not associated with more comments; changes that include tests receive more comments, largely because they are larger. The case studies are consistent with these results: the comment count often reflects how long a report remains open and who reviews it, rather than the property named by each hypothesis. The reading of the discussions suggests that **design uncertainty** drives the longest discussions of specifications, whereas long code reviews mostly concern correctness. As this pattern was identified after the results, it should be tested as a hypothesis documented in advance (E3), on data from another month.

**Limitations** (the complete list is in appendix A7):
- **Observational design:** the associations do not establish causation.
- **Discussion outside Gerrit:** discussions on IRC, mailing lists and in meetings are not captured.
- **Snapshot:** the data is a snapshot taken on 17–18 December 2026. A report closed in November but reopened before that date is missing, and later activity is not observed.
- **Thresholds:** some thresholds, such as the cut-offs for "several" comments, were set from the data after the first results.
- **Reading:** a single coder labelled 30 reports, with one label per report; the remaining 10 reports of the shuffled list were not reached.
- **Scope:** one month of one software ecosystem.

## References

- Holm, S. (1979). *A Simple Sequentially Rejective Multiple Test Procedure.* Scandinavian Journal of Statistics, 6(2), 65–70.
- Kovalenko, V., & Bacchelli, A. (2018). *Code Review for Newcomers: Is It Different?* CHASE 2018.
- Maipradit, R., Wang, D., Thongtanunam, P., Kula, R. G., Kamei, Y., & McIntosh, S. (2023). *Repeated Builds During Code Review: An Empirical Study of the OpenStack Community.* ASE 2023.
- Thongtanunam, P., McIntosh, S., Hassan, A. E., & Iida, H. (2017). *Review Participation in Modern Code Review.* Empirical Software Engineering, 22(2), 768–817.
- Zeileis, A., Kleiber, C., & Jackman, S. (2008). *Regression Models for Count Data in R.* Journal of Statistical Software, 27(8).
