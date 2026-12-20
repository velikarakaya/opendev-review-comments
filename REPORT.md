# Why Do Some OpenDev Code Review Reports Get Several Comments?

**Closed Gerrit changes on review.opendev.org, November 2026 (N = 4,202)**

The detail behind every number is in [`APPENDIX.md`](APPENDIX.md): full tables, sensitivity checks, an exploratory finding on design specifications, all ten case studies and all limits. Every decision and its reason is in [`DECISIONS.md`](DECISIONS.md); the results page is [`results/overview.html`](results/overview.html).

## 1. Data and what counts as a comment

A **report** is a Gerrit change. **Closed** means merged or abandoned between 2026-11-01 and 2026-12-01 UTC. Each closing time was checked, because Gerrit's date search filters on the last update, not on the close.

- **Scope:** 4,202 reports (3,554 merged, 648 abandoned) from 435 projects.
- **Download:** via the Gerrit REST API on 2026-12-17/18. For every report, the number of downloaded comments matches Gerrit's own count.
- **Archive:** all discussions are in [`data/november/discussions.json.gz`](data/november/discussions.json.gz).

**Counting rule.** A **review comment** is a comment by a reviewer who is not the report's author: a person, as Thongtanunam et al. (2017) count review participation, or an AI code reviewer (Archon, teim-ci). Not counted:
- the author's own replies;
- Zuul linter lines;
- CI commands such as `recheck`, which ask CI to run again and say nothing about the code (Maipradit et al., 2023);
- CI build results.

This leaves 10,024 of the 48,085 written items. Predictors such as size are measured on **patch set 1**, the version reviewers saw first, so they cannot be caused by the comments.

## 2. How comments are distributed

Half of the reports (**50.3%**) get **no** review comment (median 0, mean 2.39, maximum 261). Comments are very unequal: the **top 5% of reports get 50% of all comments** (Gini 0.80). The task does not define "several". The figures use 2 or more; the tests use the full count, so they do not depend on a cut-off.

![Review comments per report](figures/comment_distribution.png)

## 3. Hypotheses and method

The hypotheses were **documented before testing**: committed to GitHub on 2026-12-18, before the first test that day. The outcome definition was refined after the first results:
- CI commands were excluded (2026-12-19);
- only reviewers other than the author were counted (2026-12-19);
- AI code reviewers were added (2026-12-20).

The earlier definitions are rerun as sensitivity checks.

Five hypotheses are **confirmatory** (six tests, since H1 has two):
- **H1:** bigger changes (more lines or more files) get more review comments.
- **H3a:** code changes that do not add or change a test file get more.
- **H4:** changes to a project's most frequently changed files (top 10% over 12 months) get more.
- **H6:** authors new to the project (fewer than 3 earlier changes; Kovalenko & Bacchelli, 2018) get more.
- **H7:** changes that fail CI get more.

Four exploratory hypotheses (H2, H3b, H5, H8) are in the appendix.

**Method.** Each test is a **Spearman rank correlation**, which suits a very skewed count, with a **Holm** (1979) correction over the six tests. A **hurdle model** (Zeileis et al., 2008) then holds all predictors fixed together:
- **OR** (odds ratio): how the odds of getting *any* comment change. Above 1 means more likely.
- **RR** (rate ratio): how the *number* of comments changes among reports with at least one. 1.5 means 50% more.

## 4. Results

| | Verdict | ρ | p_Holm | OR (95% CI) | RR (95% CI) |
|---|---|---:|---:|---|---|
| **H1** lines | Supported | +0.332 | 1 × 10⁻¹⁰⁷ | 1.24 (1.11–1.38) | 1.72 (1.54–1.91) |
| **H1** files | Supported alone, not once lines are held fixed | +0.235 | 7 × 10⁻⁵³ | 0.90 (0.69–1.16) | 0.82 (0.67–1.01) |
| **H3a** | Opposite | −0.192 | 4 × 10⁻²⁶ | 1.05 (0.76–1.44)¹ | 0.67 (0.51–0.90)¹ |
| **H4** | Not robust | −0.055 | 0.022 | 0.84 (0.60–1.18)² | 1.08 (0.82–1.42)² |
| **H6** | Supported | +0.169 | 1 × 10⁻²⁷ | 2.14 (1.55–2.95) | 1.71 (1.36–2.15) |
| **H7** | Supported, but explained by review length | +0.151 | 1 × 10⁻²² | 1.24 (1.01–1.54) | 2.32 (1.83–2.93) |

Size is per log unit. ¹ For "has a test file". ² The H4 model, on the 46 projects with a list of frequently changed files.

- **H1 (supported):** 52% of the largest quarter of reports get 2+ comments, against 11% of the smallest. Lines changed stay associated with all predictors held fixed; the number of files adds nothing beyond lines.
- **H3a (opposite):** reports *with* a test file get more comments (mean 3.22 vs 1.81), mostly because they are larger. With size held fixed the difference is not robust.
- **H4 (not robust):** the weak opposite association disappears in the model and in 4 of the sensitivity checks.
- **H6 (supported):** 47% of reports by project newcomers get 2+ comments, against 26%, and the association holds in the model.
- **H7 (supported, but explained by review length):** 40% of reports that failed CI get 2+ comments, against 23%. With the number of patch sets and the time open also held fixed, the association disappears (RR 1.12, p = 0.30) or reverses (OR 0.74, p = 0.014). Both controls are partly caused by the comments, so this tests an explanation, not an effect.

The verdicts for H1, H3a, H6 and H7 are the same in all seven sensitivity checks that repeat the tests, for example people's comments only, or with CI commands counted. Reports on the main branch get more comments than those on other branches (RR 4.28).

![Hurdle model estimates, main model and H7 control](figures/models.png)

Blue circles: main model. Orange squares: with patch sets and time open held fixed. A line that does not cross 1 is significant at the 5% level.

**Exploratory.** Design specification projects (`*-specs`) are 0.8% of the reports but get 9.4% of all comments (median 9 vs 0). This was found after the first results and needs its own test (appendix A5).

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

## 6. Conclusion and limits

On OpenDev in November 2026, **larger changes** and **changes by authors new to the project** get more review comments, also with the other predictors held fixed. **CI failure** goes with more comments only because such reports stay open longer, over more patch sets. Missing tests and frequently changed files did not bring more comments. Changes with tests got more, mostly because they are larger. The case studies point the same way: the count often reflects how long a report stays open and who reviews it, more than the property each hypothesis names. Reading the discussions suggests **design uncertainty** drives the longest discussions of specs, while long code reviews are mostly about correctness. This was found after the results, so it should be tested as a hypothesis written down in advance (E3), on another month.

**Limits** (all of them in appendix A7):
- **Observational:** the associations do not show cause.
- **Discussion outside Gerrit:** IRC, mailing lists and meetings are not seen.
- **Snapshot:** the data is a snapshot from 17–18 December 2026. A report closed in November but reopened before then is missing, and later activity is not seen.
- **Cut-offs:** some cut-offs, such as the "several" thresholds, were set from the data after the first results.
- **Reading:** a single coder labelled 30 reports, with one label per report; the remaining 10 reports of the shuffled list were not reached.
- **Scope:** one month of one ecosystem.

## References

- Holm, S. (1979). *A Simple Sequentially Rejective Multiple Test Procedure.* Scandinavian Journal of Statistics, 6(2), 65–70.
- Kovalenko, V., & Bacchelli, A. (2018). *Code Review for Newcomers: Is It Different?* CHASE 2018.
- Maipradit, R., Wang, D., Thongtanunam, P., Kula, R. G., Kamei, Y., & McIntosh, S. (2023). *Repeated Builds During Code Review: An Empirical Study of the OpenStack Community.* ASE 2023.
- Thongtanunam, P., McIntosh, S., Hassan, A. E., & Iida, H. (2017). *Review Participation in Modern Code Review.* Empirical Software Engineering, 22(2), 768–817.
- Zeileis, A., Kleiber, C., & Jackman, S. (2008). *Regression Models for Count Data in R.* Journal of Statistical Software, 27(8).
