# Appendix to REPORT.md

The detail behind [REPORT.md](REPORT.md): full counting table, all hypotheses (confirmatory and exploratory), the full findings table with model estimates, every sensitivity check, the H7 control model, the exploratory design-specification finding (E2), all ten case studies and the full list of limits. Every table is built from [`results/`](results/); every decision and its reason is in [`DECISIONS.md`](DECISIONS.md).

## A1. Data and what counts as a comment

A **report** is a Gerrit change. **Closed** means merged or abandoned between 2026-11-01 and 2026-12-01 UTC; each closing time was checked, because Gerrit's date search filters on the last update.

- **Scope:** 4,202 reports (3,554 merged, 648 abandoned) from 435 projects.
- **Download:** via the Gerrit REST API on 2026-12-17/18 ([`data/november/collection.json`](data/november/collection.json)).
- **Completeness:** for every report, the number of downloaded comments matches Gerrit's own count.
- **Archive:** all discussions are in [`data/november/discussions.json.gz`](data/november/discussions.json.gz).

**What counts.** Most written items on a report are not review, so the reasoning was to count only what a reviewer says about the code. A **review comment** is a comment by a reviewer who is not the report's author: a person, as Thongtanunam et al. (2017) count review participation, or an AI code reviewer (Archon, teim-ci), whose text is code review, not a CI check. One exception was found late: on `zuul/zuul-jobs`, 4 teim-ci comments are Zuul configuration errors, not review. They are still counted; 4 of 10,024 cannot change a result. The table shows what that leaves.

| Written items on the 4,202 reports | Total | Counted |
|---|---:|:---:|
| Comments by reviewers who are people | 8,479 | yes |
| Comments by AI code reviewers | 1,545 | yes |
| The author's own replies | 6,056 | no |
| Linter lines by Zuul (e.g. `pep8: E501 line too long`) | 621 | no |
| CI commands such as `recheck` | 2,327 | no |
| CI build results | 29,057 | no |

- **CI commands** are left out because they ask CI to run again and say nothing about the code. This follows the OpenStack Project Team Guide, Maipradit et al. (2023) and Brus et al. (2025).
- **Bots:** all 81 automated accounts are listed in `bot_accounts.csv`. The 10 whose names do not look automated were checked by hand.

**Measuring before review.** Predictors such as size and test files are measured on **patch set 1**, the version reviewers saw first. This way a predictor cannot be caused by the comments themselves.

## A2. How comments are distributed

Half of the reports (**50.3%**) get **no** review comment (median 0, mean 2.39, maximum 261). Comments are very unequal: the **top 5% of reports get 50% of all comments** (Gini 0.80).

![How unequal the comments are, and the long tail](figures/comment_concentration.png)

The task does not define "several", so it was taken from the data:

| "Several" cut-off | Comments | Reports |
|---|---:|---:|
| Above the median | 1+ | 49.7% |
| Top quarter | 3+ | 21.6% |
| Top tenth | 7+ | 8.9% |
| Top 5% | 11+ | 4.8% |

The figures use "more than once" (2+). The tests use the full count, so they do not depend on a cut-off.

![Review comments per report](figures/comment_distribution.png)

Projects differ a lot. Among the 15 largest, the share of reports with 2+ comments ranges from 2% (`openstack/mistral`) to 79% (`wandertracks/wandertracks-android`, whose reports are written by an AI coding agent and reviewed by the AI reviewer Archon).

![Review comments per report in the 15 projects with the most reports](figures/comment_projects.png)

## A3. All hypotheses and their reasoning

The hypotheses were documented before testing (committed to GitHub on 2026-12-18, before the first test that day). The outcome definition was refined after the first results: CI commands were excluded (2026-12-19), only reviewers other than the author were counted (2026-12-19), and AI code reviewers were added (2026-12-20); the earlier definitions are rerun as sensitivity checks. Six tests are **confirmatory** (H1 lines, H1 files, H3a, H4, H6, H7); the others are **exploratory**.

| | Hypothesis | Reasoning |
|---|---|---|
| **H1** | Bigger changes (more lines or more files changed) get more review comments. | More code gives reviewers more to question. |
| H2 *(expl.)* | Very small changes (1–5 lines) get more comments *per changed line* than medium changes (6–127 lines). | Every line of a tiny change is read closely. |
| **H3a** | Code changes that do not add or change a test file get more review comments. | Reviewers ask for tests. |
| H3b *(expl.)* | Changes whose commit message does not explain why (22 words or fewer) and has no bug link get more review comments. | Reviewers ask why the change is needed. |
| **H4** | Changes to a project's most frequently changed files (top 10% over the last 12 months) get more review comments. | Central files are reviewed more carefully. |
| H5 *(expl.)* | When a review bot leaves an unclear comment on a line, people follow up with questions. | People ask what an unclear bot comment means. |
| **H6** | Authors new to the project (fewer than 3 earlier changes) get more review comments. | Newcomers do not yet know the project, so reviewers explain more. Newcomer as defined by Kovalenko & Bacchelli (2018). |
| **H7** | Changes that fail CI (a failing Zuul vote) get more review comments, not counting `recheck` commands. | A failure draws reviewers' attention. |
| H8 *(expl.)* | Changes that wait longer for their first review by a person get more review comments, with size held fixed. | Changes that are hard to review wait longer and are discussed more. |

**Method.** Each hypothesis is tested with a **Spearman rank correlation**, which suits a very skewed count. The six confirmatory tests are corrected with **Holm** (1979). One **hurdle model** (Zeileis et al., 2008) puts all predictors together and asks two questions:
- whether a report gets any comment (odds ratio, OR);
- how many it gets once it has one (rate ratio, RR).

Every confirmatory test is repeated under other assumptions (sensitivity checks) and in subgroups.

## A4. All findings, sensitivity checks and the H7 control

| | Result | ρ | p_Holm | Mean (yes vs no) | Model: any comment, OR (95% CI) | Model: how many, RR (95% CI) |
|---|---|---:|---:|---|---|---|
| **H1** lines | **Supported** | +0.332 | 1 × 10⁻¹⁰⁷ | — | 1.24 (1.11–1.38) | 1.72 (1.54–1.91) |
| **H1** files | **Supported**, but not once lines are held fixed | +0.235 | 7 × 10⁻⁵³ | — | 0.90 (0.69–1.16) | 0.82 (0.67–1.01) |
| H2 | Not interpreted: per-line density rises on its own when the line count is tiny | r = +0.081 | *expl.* | 0.31 vs 0.06 per line | — | — |
| **H3a** | **Opposite**: changes *with* a test file get more comments | −0.192 | 4 × 10⁻²⁶ | 1.81 vs 3.22 | with a test file: 1.05 (0.76–1.44) | with a test file: 0.67 (0.51–0.90) |
| H3b | **Opposite** (short messages get fewer) | −0.169 | *expl.* | 1.67 vs 2.62 | 0.72 (0.50–1.05) | 1.03 (0.75–1.40) |
| **H4** | **Opposite but not robust**: significant here, not in 4 of the checks or in the model | −0.055 | 0.022 | — | 0.84 (0.60–1.18)¹ | 1.08 (0.82–1.42)¹ |
| H5 | Not tested: needs its own hand labelling (future work) | — | — | — | — | — |
| **H6** | **Supported** | +0.169 | 1 × 10⁻²⁷ | 4.07 vs 2.08 | 2.14 (1.55–2.95) | 1.71 (1.36–2.15) |
| **H7** | **Supported**, but not once review length is held fixed (see below) | +0.151 | 1 × 10⁻²² | 3.80 vs 1.52 | 1.24 (1.01–1.54) | 2.32 (1.83–2.93) |
| H8 | **Weak**: with size fixed, associated with how many comments, not with getting any | +0.079 | *expl.* | — | 1.05 (0.99–1.11)² | 1.07 (1.00–1.14)² |

*expl.*: exploratory, not corrected. Model columns: the hurdle model with all predictors held fixed; OR and RR above 1 mean more comments. For size (H1) and H8 they are per log unit. ¹ The H4 model, on the 46 projects with a list of frequently changed files. ² The H8 model: waiting time, size and main branch, on reports reviewed by a person.

**What holds up.** Four things are associated with more review comments, both alone and in the hurdle model with the others held fixed:
- **Size:** 11% of the smallest quarter of reports get 2+ comments, against 52% of the largest quarter. The association is mainly with lines added (ρ = +0.341), not lines deleted (+0.058). Model: OR 1.24, RR 1.72 per log line.
- **Newcomer author:** 47% vs 26% get 2+ comments. Model: OR 2.14, RR 1.71.
- **CI failure:** 40% vs 23% get 2+ comments. Model: OR 1.24, RR 2.32.
- **Main branch** (a control, not a hypothesis): RR 4.28.

**What does not hold up.**
- **H3a:** the opposite result for test files is partly size. With size held fixed, reports with a test file get fewer comments once commented (RR 0.67). With project fixed effects even that disappears. It also disappears in the H7 control model, with the number of patch sets and the time open held fixed (RR 1.15, p = 0.19).
- **H4:** the result depends on choices. Counting only people's comments gives no association at all (ρ = −0.016).
- **H7:** a CI failure on the final patch set alone goes the other way (ρ = −0.051).
  - A control model adds the number of patch sets and the time open to the hurdle model.
  - With those held fixed, a CI failure no longer goes with more comments: OR 0.74 (p = 0.014) for getting any comment, RR 1.12 (p = 0.30) for how many.
  - So the H7 association comes from reports that stay open longer, with more patch sets, more CI runs and more review rounds.
  - Both controls are partly caused by the comments themselves, so the model tests an explanation; it does not estimate an effect.
  - Size, newcomer and main branch stay associated under the same control (RR 1.37, OR 1.65, RR 2.61).

![Hurdle model estimates, main model and H7 control](figures/models.png)

The figure shows every predictor of the hurdle model, in the main model (blue circles) and in the H7 control (orange squares). A line that does not cross 1 is significant at the 5% level.

**Sensitivity.** H1, H3a, H6 and H7 give the same result in every check that repeats all six tests:
- without bots, the AI agent and DNM;
- comments by people only;
- with linters and author replies;
- line comments only;
- the final patch set;
- the main branch only;
- counting CI commands.

In addition:
- **Project fixed effects:** the model with fixed effects gives the same associations for size, newcomers, CI failure and main branch.
- **People only:** counting only people's comments gives the same verdicts as the main count except H4, with weaker H1 (ρ = 0.178) and H3a (ρ = −0.076).
- **Why the Spearman values shrink:** the 4,202 reports hold two automated groups at opposite ends. The AI coding agent's 289 large reports with tests get many comments, mostly from the AI reviewer Archon; the release and proposal bots' 422 small reports without tests get almost none. Together they stretch the rank correlation for size and tests.
- **The two-part model on those subsets** (added 2026-12-20 after a review): refitted without bots, the AI agent and DNM (3,413 reports) and on people's comments only. Size (lines), test files, newcomers and CI failure keep their direction and significance in both. For tests the "how many" ratio stays at 0.67 and 0.68 (main 0.67). Two other terms change: the number of files becomes significant below 1 for "any comment" in both (OR 0.78 and 0.77), and the main branch is no longer significant for "any comment" with people only (OR 1.35, p = 0.13). Rows in `results/sensitivity.csv`.

## A5. Exploratory finding: design specifications (E2)

E2 was found after the first results, so it is **exploratory**, not a test of a hypothesis written down beforehand.

Some OpenDev projects hold design documents rather than code. Their names end in `-specs`, for example `openstack/nova-specs`. A spec proposes how a feature should work before it is built, so reviewers debate the design itself.

| | Spec reports | Other reports |
|---|---:|---:|
| Reports | 35 (0.8%) | 4,167 |
| Median comments | **9** | 0 |
| Mean comments | 27.1 | 2.2 |
| Share with 2+ comments | 66% | 29% |
| Share of all review comments | **9.4%** | 90.6% |

Spearman ρ = +0.09 (p = 5 × 10⁻⁹). The ρ is small because only 35 of 4,202 reports are specs. The medians show the size of the difference.

**Where it holds:**
- **merged and abandoned:** ρ +0.074 and +0.177;
- **open 31–365 days:** median 27 vs 1;
- **open more than a year:** median 6 vs 1.
- **Not significant for reports open 30 days or less** (ρ +0.029, p = 0.089; median 1 vs 0, 15 specs).

So specs get many comments when they stay in discussion over weeks or months.

**Examples:**
- `nova-specs` #1008081 (cross-cell live migration): 261 comments;
- `nova-specs` #975635 (PCI passthrough groups): 173;
- `glance-specs` #970214: 60;
- `ironic-specs` #1006205: 59.

All of these come from people; none are from the AI reviewers.

![E2: design specifications](figures/e2.png)

## A6. Case studies: all ten reports

For each confirmatory hypothesis, two reports were chosen **by a written rule**, not by hand:
- **Fits:** the most typical report with 2+ comments in the situation the hypothesis describes.
- **Goes against:** the report in the same situation with 0 comments that is closest in size.

The cases were drawn on the people-only count, before AI reviewers were counted, so a "goes against" report can show AI comments in the *Comments* column, which uses the main count. The 10 reports were read by hand.

| Case | Report | Comments (main count) | Supports? | What the report shows |
|---|---|---:|:---:|---|
| H1 fits | [#1014153](https://review.opendev.org/c/starlingx/stx-puppet/+/1014153) | 7 | Y | 332 lines; two reviewers raise real problems (a `dmsetup` grep that could remove another volume group's entries). Size is inflated by two mirrored files. |
| H1 against | [#1014391](https://review.opendev.org/c/inaugust/gerrit-change-network/+/1014391) | 2 | N | 333 lines by the AI coding agent; the only comments are 2 messages by the AI reviewer, and a person approved without comment. Chosen as a 0-comment report on the people-only count. |
| H3a fits | [#1008969](https://review.opendev.org/c/starlingx/config/+/1008969) | 4 | N | No test file, but all comments are about design (duplicate code, a needless constant), not tests. |
| H3a against | [#1013068](https://review.opendev.org/c/openstack/neutron-fwaas/+/1013068) | 0 | N | Type annotations only. It needs no test, yet H3a counts it as "code without tests". |
| H4 fits | [#1014152](https://review.opendev.org/c/starlingx/config/+/1014152) | 4 | N | Sibling of H1 fits (same author and subject). The comments are about tests and unused fields, not core files. |
| H4 against | [#1016013](https://review.opendev.org/c/starlingx/stx-puppet/+/1016013) | 0 | N | A "DNM" verification build: DNM was in the message body, which the title-only rule missed. |
| H6 fits | [#1006029](https://review.opendev.org/c/openstack/ovsdbapp/+/1006029) | 4 | Y | Two reviewers explain the intended behaviour to a project newcomer, who reworks the change. |
| H6 against | [#1014162](https://review.opendev.org/c/openstack/aodh/+/1014162) | 0 | N | Small security fix with a test, approved by two +2 votes in 15 hours. The author is new to the project but not to OpenDev. |
| H7 fits | [#1008093](https://review.opendev.org/c/openstack/bifrost/+/1008093) | 4 | N | CI failed three times, but the comments are about a checksum and a release note, not the failures. Open 7 weeks. |
| H7 against | [#978480](https://review.opendev.org/c/openstack/codegenerator/+/978480) | 0 | N | CI had failed; the author approved and merged their own change, so no one else reviewed it. |

**What the cases show.**
- **Support:** only 2 of the 10 cases support their hypothesis (H1 fits and H6 fits).
- **Comments about other things:** in the other "fits" cases, the comments are about design or release notes, not about what the hypothesis names.
- **Measures that miss the idea:**
  - "no test file" includes refactors that need no test;
  - "new to the project" includes experienced OpenDev contributors;
  - the DNM rule only reads the title.
- **Reports with no comment:** these are often approved with votes alone, merged by a single maintainer, or reviewed only by an AI reviewer.

## A7. All limits

- **Observational:** the associations do not show cause.
- **Discussion outside Gerrit:** discussion on IRC, mailing lists and in meetings is not seen.
- **AI-marked comments:** 159 comments by people carry AI-tool markers.
- **AI review concentration:** 80% of AI review comments are on reports by the AI coding agent.
- **Core files:** the measure (change frequency) differs from the defect-based "risky files" of Thongtanunam et al. (2015).
- **Cut-offs:** the "several" cut-offs and the 22-word cut-off come from the data and were set again on all 4,202 reports after the first results.
- **Earlier changes (H6 OpenDev-wide):** Gerrit's `mergedbefore:` search misses some old merges. When merge times are checked one by one, 2 of the 176 OpenDev-newcomer reports (#306078, #996170) had 3 or more earlier merged changes.
- **Snapshot:** the data is a snapshot from 17–18 December 2026. A report closed in November but reopened before then is missing, and later activity is not seen.
- **Scope:** one month of one ecosystem.

## A8. Reading the discussions (exploratory)

This reading was added on 2026-12-20, after the main results, to examine what reviewers actually write; see DECISIONS.md, "Reading discussions". The codebook ([`docs/reading_codebook.md`](docs/reading_codebook.md)) and the draw ([`scripts/draw_reading.py`](scripts/draw_reading.py)) were committed before any reading.

**What was read.**
- **Top 20:** the 20 reports with the most review comments (42 to 261 each).
- **Comparison 20:** drawn at random (seed 2026) from reports with 2–10 review comments.
- **Discussions:** the full discussion of each of the 30 read reports (3,634 items of all kinds, one record per report) is in [`data/november/reading_discussions.json.gz`](data/november/reading_discussions.json.gz).
- **Reading procedure:** the 40 reports were listed in shuffled order (seed 2026) without their group. Rows 1–30 were read in that order (17 top, 13 comparison), so the point at which reading stopped did not depend on the reports. Rows 31–40 (3 top, 7 comparison) were not reached and were removed.
- **Labels:** each report received one label: its main topic (codebook topics D, B, T, X, S, P), and yes/no for whether any reviewer requests tests, asks for a rationale, or mentions CI. Labels and notes: [`data/november/reading_labels.csv`](data/november/reading_labels.csv).
- **Counts:** [`scripts/analyse_reading.py`](scripts/analyse_reading.py) joins the labels with the group and the report variables and writes [`results/reading_summary.csv`](results/reading_summary.csv) and [`results/reading_reports.csv`](results/reading_reports.csv).

**E3, main topic per report:**

| Main topic | Top: specs (5) | Top: code (12) | Comparison (13) | All (30) |
|---|---:|---:|---:|---:|
| Design (D) | **5** | 3 | 0 | 8 |
| Correctness (B) | 0 | 5 | 7 | **12** |
| Style (S) | 0 | 3 | 1 | 4 |
| Tests (T) | 0 | 1 | 2 | 3 |
| Process (P) | 0 | 0 | 3 | 3 |
| Docs and wording (X) | 0 | 0 | 0 | 0 |

All 5 specs are design arguments. Among the 12 long code reports, only 3 are mainly design (#1004604, #981400, #1007018). Correctness is the plurality, and the AI reviewers' contributions are mostly correctness. So "the most-discussed reports are design arguments" holds for specs only.

**H3a, H3b and H7:** reports where it happens at least once.

| Question | Group | Reports |
|---|---|---:|
| H3a: asks for tests (code reports only) | no test file in patch set 1 | 5 of 11 (45%) |
| | test file in patch set 1 | 8 of 14 (57%) |
| H3b: asks why | short message, no bug link | 5 of 8 (63%) |
| | other messages | 13 of 22 (59%) |
| H7: mentions CI | CI failed | 5 of 20 |
| | CI did not fail | 1 of 10 |

- **H3a:** code reports only, as the codebook says (the 5 specs have no code). The gap is small on 25 reports: the same direction as the opposite result in §4, but not strong evidence.
- **H3b:** no difference, which agrees with the weak result.
- **H7:** in 15 of the 20 reports where CI failed, nobody talks about the failure. This supports the control model: failure marks longer reviews, not more discussion.

**Notes from the reading.**
- On two Cyborg reports the AI reviewer dominates: on #997054, 41 of 47 comments are AI, the same findings repeated across patch sets (double unlock, CONFIG_VFIO_MDEV, commit message vs code).
- Single reviewers can make a long discussion: on #975635 one reviewer wrote 108 of 173 comments, on #1007018 one reviewer 54 of 65.
- #1008081 (261 comments, 5 core reviewers) ends with a decision to merge the spec and keep discussing during implementation.
- On #971174 one reviewer's −1 doubted the code ("looks like it may be AI").

**Limits of this reading.** One reader, one label per report, so how often something happens within a report is not measured. 30 of the 40 drawn reports. Some y labels are weak (noted in the worksheet). The comparisons describe; they do not test.

## References

- Brus, Y., Maipradit, R., Barr, E. T., & McIntosh, S. (2025). *Rechecking Recheck Requests in Continuous Integration: An Empirical Study of OpenStack.* ASE 2025.
- Holm, S. (1979). *A Simple Sequentially Rejective Multiple Test Procedure.* Scandinavian Journal of Statistics, 6(2), 65–70.
- Kovalenko, V., & Bacchelli, A. (2018). *Code Review for Newcomers: Is It Different?* CHASE 2018.
- Maipradit, R., Wang, D., Thongtanunam, P., Kula, R. G., Kamei, Y., & McIntosh, S. (2023). *Repeated Builds During Code Review: An Empirical Study of the OpenStack Community.* ASE 2023.
- OpenStack Project Team Guide. *How to Handle Test Failures.* https://docs.openstack.org/project-team-guide/testing.html
- Thongtanunam, P., McIntosh, S., Hassan, A. E., & Iida, H. (2015). *Investigating Code Review Practices in Defective Files.* MSR 2015.
- Thongtanunam, P., McIntosh, S., Hassan, A. E., & Iida, H. (2017). *Review Participation in Modern Code Review.* Empirical Software Engineering, 22(2), 768–817.
- Zeileis, A., Kleiber, C., & Jackman, S. (2008). *Regression Models for Count Data in R.* Journal of Statistical Software, 27(8).
