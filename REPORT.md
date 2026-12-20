# Why Do Some OpenDev Code Review Reports Get Several Comments?

**Closed Gerrit changes on review.opendev.org, November 2026 (N = 4,202)**

---

## 1. Summary

Code review is used for knowledge transfer, team awareness and finding alternative solutions, not only for finding defects (Bacchelli & Bird, 2013); it also spreads knowledge of the system across developers (Rigby & Bird, 2013). This report looks at how review comments are spread over the **4,202 reports** (Gerrit changes) closed on [review.opendev.org](https://review.opendev.org) in November 2026 (**3,554 merged**, **648 abandoned**, **435 projects**).

- **Comments are very unequal.** A review comment is a comment by a reviewer who is not the report's author: a person (as in Thongtanunam et al., 2017) or an AI code reviewer. Half of the reports (**50.3%**, 2,114) get **no** review comment (median **0**, mean **2.39**, maximum **261**). The **top 5%** of reports get **50.3%** of the 10,024 comments (Gini **0.80**).
- **Three hypothesised factors, and the main branch, are associated with more comments** (Spearman with Holm correction over the six confirmatory tests; Holm, 1979; and a hurdle model, Zeileis et al., 2008):
  1. **Size (H1):** lines changed, ρ = **+0.332**; files changed, ρ = **+0.235**. The association is mainly with **lines added** (E1, ρ = +0.341; lines deleted +0.058).
  2. **Newcomer author (H6):** fewer than 3 earlier changes in the project (Kovalenko & Bacchelli, 2018). Mean **4.07** vs **2.08**, ρ = **+0.169**.
  3. **CI failure (H7):** Zuul failed at least once. Mean **3.80** vs **1.52**, ρ = **+0.151**, with `recheck` and other CI commands not counted.
  4. **Main branch** (a control in the model): rate ratio **4.28** among reports that get a comment.
- **Opposite to the hypotheses:** code changes **without** a test file get **fewer** comments (H3a, ρ = −0.192). Reports with a larger share of "core" (frequently changed) code files also get fewer (H4, ρ = −0.055), but this H4 result does not hold in four of the sensitivity checks.

---

## 2. Data and Method

### 2.1 Data
A report is a Gerrit change, and closed means `MERGED` or `ABANDONED` with a closing time in `[2026-11-01, 2026-12-01)` UTC: the submit time for merged changes, and the last abandon message for abandoned ones. `scripts/download_all.py` uses the Gerrit REST API (`mergedafter:`/`mergedbefore:` and checks each closing time, because `after:`/`before:` filter on the last update). This finds **20** November closures last updated in December and leaves out **19** earlier closures updated in November. For every report, the number of downloaded Comments-tab comments matches Gerrit's `total_comment_count`.

The data was downloaded on 2026-12-17 and 2026-12-18:
- change list and comments: 19:13–20:16 UTC on Dec 17;
- messages: 21:19 UTC on Dec 17;
- patch sets: 22:13–22:18 UTC on Dec 17;
- file histories: 07:24–08:21 UTC on Dec 18.

These are the modification times of the saved files, recorded in [`data/november/collection.json`](data/november/collection.json). All discussions (emails removed) are in [`data/november/discussions.json.gz`](data/november/discussions.json.gz).

Size, files, test files, core files and the commit message are measured on **patch set 1**, the version reviewers saw first. Translation, lock, generated and vendored files are left out (`scripts/file_rules.py`).

### 2.2 What is counted
Analyses are biased when bots are not identified (Golzadeh et al., 2021). All **81 automated accounts** are listed in `data/november/bot_accounts.csv`. The 10 whose names do not look automated were checked by hand: 8 bots and 2 that mix CI results with a person's comments.

| Comments on the 4,202 reports | Total | Reports with ≥1 | Counted |
|---|---:|---:|:---:|
| Reviewers who are people, not the author (5,666 line + 2,813 change-level) | 8,479 | 1,809 | **Yes** |
| AI code reviewers: `Archon [review agent]` and `teim-ci` (658 line + 887 change-level) | 1,545 | 329 | **Yes** |
| The author's replies | 6,056 | 1,375 | No |
| Linter line comments by Zuul (e.g. `pep8: E501 line too long`) | 621 | 115 | No |
| CI commands typed by people (`recheck`, `reverify`, `regate`, `check experimental`, `run-…`) | 2,327 | 1,016 | No |
| CI build results (Zuul and third-party CI) | 29,057 | 4,136 | No |
| **All written comments** | **48,085** | **4,144** | |

- **People:** following Thongtanunam et al. (2017), messages by the patch author and by automated tools are removed.
- **AI code reviewers:** their review text is counted because it is code review, not a CI check.
- **CI commands:** a comment that starts with a CI command is left out whole. The OpenStack Project Team Guide asks for a reason after `recheck`, and Maipradit et al. (2023) and Brus et al. (2025) treat these comments as requests to re-run CI.

### 2.3 Tests
The hypotheses (H1–H8) and the six confirmatory tests (**H1 lines, H1 files, H3a, H4, H6, H7**) were written in `DECISIONS.md` before any test. Each test is a **Spearman rank correlation**, with **Holm** correction over the six confirmatory tests. One **hurdle model** (Zeileis et al., 2008) puts the predictors together, with standard errors clustered by project. It has two parts: a logit for getting any comment, and a zero-truncated negative binomial for how many comments a report gets once it has one (α = 3.14). Each confirmatory test is repeated in the sensitivity checks of `results/sensitivity.csv` and in status and age subgroups.

---

## 3. Distribution of Comments

The task does not define "several", so the cut-offs come from percentiles of all 4,202 reports: **above the median (1+)**, **top quarter (3+)**, **top tenth (7+)** and **top 5% (11+)**. The figures use **2 or more** ("more than once"). The tests use the full count, so they do not depend on these cut-offs.

| Comments | Group | Reports | % of reports | Comments | % of comments |
|---|---|---:|---:|---:|---:|
| 0 | none | 2,114 | 50.3% | 0 | 0.0% |
| 1–2 | above the median (1+: 49.7%) | 1,180 | 28.1% | 1,512 | 15.1% |
| 3–6 | top quarter (3+: 21.6%) | 532 | 12.7% | 2,139 | 21.3% |
| 7–10 | top tenth (7+: 8.9%) | 176 | 4.2% | 1,426 | 14.2% |
| 11+ | top 5% (11+: 4.8%) | 200 | 4.8% | 4,947 | 49.4% |
| **Total** | | **4,202** | **100%** | **10,024** | **100%** |

![Review comments per report](figures/comment_distribution.png)

Review comments are much more unequal than all comments together:

| Count | Gini | Top 5% of reports get |
|---|---:|---:|
| Review comments | 0.80 | 50.3% |
| All written comments | 0.54 | 33.5% |
| CI build results | 0.45 | — |

Three quarters of reports get 4 or more CI build results. The top 1% of reports get 23.3% of review comments. The most-discussed report is `#1008081`, *"Add cross-cell-live-migration spec"*, with 261 comments, all by people.

![Concentration (Lorenz curve and log-log tail)](figures/comment_concentration.png)

The 15 projects with the most reports hold 1,504 reports. Their share of reports with 2 or more comments ranges from **2%** (`openstack/mistral`) to **79%** (`wandertracks/wandertracks-android`). The two `wandertracks` projects are at the top: their reports are written by an AI coding agent and reviewed by the AI reviewer `Archon`.

![Review comments per report in the 15 projects with the most reports](figures/comment_projects.png)

---

## 4. Hypotheses and Results

### 4.1 Overview

| ID | Hypothesis | n | Spearman ρ | p (Holm for confirmatory) | Mean (yes vs no) | Result |
|---|---|---:|---:|---:|---|---|
| **H1** lines | Changes with more lines changed and more files changed get more reviewer comments. | 4,202 | **+0.332** | 1.0 × 10⁻¹⁰⁷ | — | **Supported** |
| **H1** files | (as above, files changed) | 4,202 | **+0.235** | 6.5 × 10⁻⁵³ | — | **Supported** (not with lines held fixed) |
| H2 *(expl.)* | Very small changes (1–5 lines) have a higher comment density (reviewer comments per changed line) than medium-sized changes (6–127 lines). | 3,115 | r = +0.081 | 3.9 × 10⁻⁵ | 0.31 vs 0.06 per line (counts: 0.67 vs 1.62) | **Not interpreted** |
| **H3a** | Code changes with no test files in the diff get more reviewer comments. | 3,041 | **−0.192** | 4.0 × 10⁻²⁶ | 1.81 vs 3.22 | **Opposite** |
| H3b *(expl.)* | Changes with a short commit message (≤ 22 words) lacking rationale and no bug link get more reviewer comments. | 4,202 | −0.169 | 2.7 × 10⁻²⁸ | 1.67 vs 2.62 | **Opposite** |
| **H4** | Changes touching files in the top 10% of 12-month change frequency in their project get more reviewer comments (tested as the share of such files). | 1,741 | **−0.055** | 0.022 | — | **Opposite**, not robust |
| H5 *(expl.)* | In sampled case studies, ambiguous review-bot line comments are followed by human follow-up questions. | — | — | — | — | **Not tested** (future work) |
| **H6** | Authors with fewer than 3 earlier changes in the project get more reviewer comments. | 4,202 | **+0.169** | 1.1 × 10⁻²⁷ | 4.07 vs 2.08 | **Supported** |
| **H7** | Changes with a failing Verified/Zuul result get more reviewer comments (excluding CI commands such as `recheck`). | 4,202 | **+0.151** | 1.5 × 10⁻²² | 3.80 vs 1.52 | **Supported** |
| H8 *(expl.)* | Longer time from ready-for-review to first human review is associated with more reviewer comments, controlling for size. | 3,407 | +0.079 | 4.4 × 10⁻⁶ | — | **Weak:** with size held fixed, associated with how many (RR 1.07, p = 0.044), not with getting any (p = 0.085) |
| E1 *(expl.)* | Lines added vs lines deleted. | 4,202 | +0.341 / +0.058 | 7.5 × 10⁻¹¹⁵ / 1.5 × 10⁻⁴ | — | Added: associated; deleted: weak |
| E2 *(expl.)* | Design specification projects (`*-specs`) get more comments. | 4,202 | +0.090 | 5.1 × 10⁻⁹ | 27.06 vs 2.18 | **Associated** |

### 4.2 Size (H1, H2, E1)
The share of reports with 2 or more comments rises over the size quarters:

| Lines changed on patch set 1 | 0–5 | 6–28 | 29–123 | 124+ |
|---|---:|---:|---:|---:|
| Reports with 2 or more comments | 11% | 22% | 34% | 52% |

Split by direction (**E1**): lines added go from 10% to 53% over their quarters (ρ = +0.341), while lines deleted are only weakly associated (ρ = +0.058).

**H2** finds more comments per line for very small reports (0.31 vs 0.06). This is not interpreted, because comments per line rise on their own when the line count is tiny: one comment on two lines is 0.5 per line. In plain counts, very small reports get fewer comments (0.67 vs 1.62).

![H1 lines and files changed](figures/h1.png)
![E1 lines added vs deleted](figures/e1.png)

### 4.3 Newcomers (H6)
**47%** of reports by project newcomers get 2 or more comments (mean 4.07, median 1), against **26%** for other authors (mean 2.08, median 0). Using newcomers to OpenDev as a whole instead of to the project gives a weaker association (ρ = +0.133).

![H6 author experience](figures/h6.png)

### 4.4 CI failures (H7) and tests and commit messages (H3a, H3b)
- **H7:** **40%** of reports where Zuul failed get 2 or more comments (mean 3.80), against **23%** (mean 1.52). If CI commands were counted, H7 would rise to ρ = +0.250 (49% vs 23%).
- **H7 on the final patch set:** a failure on the final patch set alone is associated with slightly **fewer** comments (ρ = −0.051).
- **H3a:** code changes **with** a test file get 2 or more comments 41% of the time (mean 3.22), against 24% without one (mean 1.81). H3a is not supported.
- **H3b:** short messages without a bug link get 2 or more comments 17% of the time, against 34% for the others. The short-message rule agrees with hand labels at κ = 0.63; H3b is exploratory.

![H7 CI failure, with and without CI commands](figures/h7.png)
![H3 test files and commit message](figures/h3.png)

### 4.5 Core files (H4), waiting time (H8) and specification projects (E2)
- **H4:** reports with a larger share of core files get slightly fewer comments (ρ = −0.055, p_Holm = 0.022). Two caveats:
  - This does not hold in four of the checks (Section 4.6), and the hurdle model finds no association.
  - The core-file measure (change frequency) differs from the "risky files" of Thongtanunam et al. (2015), which are files with earlier defects and which they found are reviewed less rigorously.
- **H8:** a longer wait for the first review by a person is weakly associated with more comments (ρ = +0.079). With size held fixed (H8 model below), it is associated with how many comments a report gets (RR 1.07, p = 0.044) but not with getting any (p = 0.085). A report that stays open longer has more time to collect comments, so this is hard to read.
- **E2:** the **35** reports in design-specification projects (`*-specs`) average **27.06** comments (median 9; 66% get 2 or more), against 2.18 (median 0; 29%) elsewhere.

![H4 core files](figures/h4.png)
![E2 design specification projects](figures/e2.png)

### 4.6 Hurdle model and sensitivity checks

| Predictor | Any comment: OR (95% CI) | p | How many: RR (95% CI) | p |
|---|---:|---:|---:|---:|
| `log_lines` (H1) | **1.24** (1.11–1.38) | 1.2 × 10⁻⁴ | **1.72** (1.54–1.91) | 4.6 × 10⁻²³ |
| `log_files` (H1) | 0.90 (0.69–1.16) | 0.40 | 0.82 (0.67–1.01) | 0.063 |
| `has_test_first` (H3a) | 1.05 (0.76–1.44) | 0.78 | **0.67** (0.51–0.90) | 0.007 |
| `short_no_rationale` (H3b) | 0.72 (0.50–1.05) | 0.086 | 1.03 (0.75–1.40) | 0.87 |
| `newcomer_project` (H6) | **2.14** (1.55–2.95) | 3.8 × 10⁻⁶ | **1.71** (1.36–2.15) | 5.6 × 10⁻⁶ |
| `zuul_failed_any` (H7) | **1.24** (1.01–1.54) | 0.044 | **2.32** (1.83–2.93) | 3.0 × 10⁻¹² |
| `branch_main` (control) | **1.80** (1.20–2.69) | 0.004 | **4.28** (3.00–6.11) | 1.1 × 10⁻¹⁵ |
| `core_share` (H4 model) | 0.84 (0.60–1.18) | 0.32 | 1.08 (0.82–1.42) | 0.59 |
| `log_hours` (H8 model) | 1.05 (0.99–1.11) | 0.085 | **1.07** (1.00–1.14) | 0.044 |

With the other predictors held fixed:
- Lines, newcomer authorship and CI failure are associated with both getting a comment and getting more comments.
- Files changed are not associated with either.
- Having a test file is associated with fewer comments in the count part only.

**Sensitivity checks** (`results/sensitivity.csv`):

**Checks that change the data or the count.** Each repeats all six confirmatory tests.
- **Same six results:** final patch set, `master`/`main` only, and counting CI commands.
- **H4 is no longer significant; the other five results stay** in four checks:
  - without bots, the AI agent and DNM (3,413 reports);
  - people only, without AI reviewers;
  - with linters and author replies;
  - line comments only.
- **Without bots, the AI agent and DNM:** H1 lines is weaker without these reports (ρ = 0.250). The AI coding agent's 289 reports are large (median 308 lines, against 28 overall), and only 1.0% of them get no comment.
- **People only:** H1 lines ρ = 0.178, H3a −0.076, H6 0.216, H7 0.134.

**Checks of one hypothesis.**
- **H4 with all files counted:** −0.092, still opposite.
- **H4 "touches any core file":** −0.002, no association.
- **H6 OpenDev-wide newcomers:** +0.133.
- **H7 failure on the final patch set:** −0.051, which flips the direction.

**Subgroups.**
- Merged reports and reports open ≤ 30 days keep all six results.
- Reports open 31–365 days keep five (H4 differs).
- Abandoned reports and reports open over a year keep four (H3a and H4 differ).

**Other models.**
- A plain negative binomial and a model with project fixed effects (43 of 46 projects) give the same associations for lines, newcomers, CI failure and main branch.
- With project fixed effects, `has_test_first` is no longer associated in the count part (RR 0.90, p = 0.39); in the any-comment part it is associated with a higher chance of a comment (OR 1.43, p = 0.012).

---

## 5. Case Studies

For each confirmatory hypothesis, two reports were chosen **by a written rule** (`scripts/draw_cases.py`), not by hand and not at random. Both come from the situation the hypothesis describes:
- **Fits:** the most typical report with 2 or more comments, meaning its count is closest to that group's median.
- **Goes against:** a report with 0 comments that is closest in size to the "fits" report.

Cases were chosen on the count of comments by people, and the table shows the current count. Case studies cover the five pre-registered confirmatory hypotheses (H1, H3a, H4, H6, H7); the exploratory ones (H2, H3b, H5, H8) are reported from the full data only. Each case was read by hand and labelled **Y** (supports the hypothesis) or **N** (does not).

| Case | Report | Comments | Label | What the report shows |
|---|---|---:|:---:|---|
| H1 fits | [`#1014153`](https://review.opendev.org/c/starlingx/stx-puppet/+/1014153) `starlingx/stx-puppet` | 7 | **Y** | Large report (332 lines). Two reviewers left 7 comments on patch sets 1–2, six about the code and one a wording nit, for example that a `dmsetup` grep can match and remove another volume group's entries. The size is inflated by two near-identical files (trixie and bullseye `lvm.pp`). |
| H1 against | [`#1014391`](https://review.opendev.org/c/inaugust/gerrit-change-network/+/1014391) `inaugust/gerrit-change-network` | 2 | **N** | Large report (333 lines) by the AI coding agent. The only comments are 2 messages by the AI reviewer Archon (one with Code-Review+1); a person gave +2 with no comment, and it merged the same day. It was chosen as a 0-comment report on the count of people; with AI reviewers counted it has 2. No evidence against size. |
| H3a fits | [`#1008969`](https://review.opendev.org/c/starlingx/config/+/1008969) `starlingx/config` | 4 | **N** | No test file and a 107-word message. All 4 comments came on patch set 12 and are about design (duplicate code, a needless constant, a term, monitor counts), not missing tests. Abandoned on a feature branch after 13 patch sets. |
| H3a against | [`#1013068`](https://review.opendev.org/c/openstack/neutron-fwaas/+/1013068) `openstack/neutron-fwaas` | 0 | **N** | Type annotations plus a `pyproject.toml` line. Two +2 votes with no comment; the only comment is a `recheck`. A change like this needs no tests, but H3a counts it as "code without tests". |
| H4 fits | [`#1014152`](https://review.opendev.org/c/starlingx/config/+/1014152) `starlingx/config` | 4 | **N** | The sibling of H1 fits (same author and subject, created 1.5 minutes apart), so the two are not independent. The comments are about test coverage and unused fields, not about caution on core files. |
| H4 against | [`#1016013`](https://review.opendev.org/c/starlingx/stx-puppet/+/1016013) `starlingx/stx-puppet` | 0 | **N** | A "DNM: verification build" in the commit message body, with Workflow−1, abandoned after one day as "lab-disproven". The DNM rule looks only at the title, so it stayed in the data. Evidence neither for nor against H4. |
| H6 fits | [`#1006029`](https://review.opendev.org/c/openstack/ovsdbapp/+/1006029) `openstack/ovsdbapp` | 4 | **Y** | A project newcomer. Two reviewers who later gave +2 first voted −1 and explained the intended behaviour; the author reworked the change. Two of the 4 comments are courtesy ("Thanks for the patch…", "lgtm, thanks a lot!"). |
| H6 against | [`#1014162`](https://review.opendev.org/c/openstack/aodh/+/1014162) `openstack/aodh` | 0 | **N** | A small security fix with a test and a release note, two +2 votes, merged in about 15 hours; the only comment is a `recheck`. The author is new to the project but not to OpenDev. |
| H7 fits | [`#1008093`](https://review.opendev.org/c/openstack/bifrost/+/1008093) `openstack/bifrost` | 4 | **N** | Zuul failed on patch sets 1, 2 and 4, and the author answered with rechecks. The 4 comments (a checksum approach, a release note) are unrelated to the failures. Open 7 weeks with 4 patch sets. |
| H7 against | [`#978480`](https://review.opendev.org/c/openstack/codegenerator/+/978480) `openstack/codegenerator` | 0 | **N** | Zuul had failed (Verified −2, then −1). The author approved their own change (+2, Workflow+1) and merged it; no one else reviewed it. |

**What the cases show.**
- **Support:** 2 of the 10 cases support their hypothesis: H1 fits and H6 fits.
- **Measures that do not capture the idea:**
  - H3a counts refactors such as type annotations as "code without tests" (`#1013068`).
  - "New to the project" includes long-time OpenDev contributors (`#1014162`), and the OpenDev-wide measure is weaker (ρ = +0.133 against +0.169).
  - The DNM rule misses DNM written in the message body (`#1016013`).
  - Size is inflated by mirrored files (`#1014153`).
- **The comments are about other things than the hypothesis.** In the H3a, H4 and H7 "fits" cases, the comments are about design, test coverage or release notes, not about missing tests, core files or the CI failure.
- **H7 may be exposure.** A report that stays open longer has more patch sets, so more CI runs and more review rounds (`#1008093`). This fits the check where a failure on the final patch set alone is associated with fewer comments (ρ = −0.051).
- **Reports with no comments.** Some are merged by a maintainer alone (`#978480`) or reviewed only with votes (`#1013068`, `#1014162`). In AI-agent projects, review is done by an AI reviewer (`#1014391`).

---

## 6. Conclusion and Threats to Validity

### Why do some reports get several comments?
On OpenDev in November 2026, more review comments are associated with:
- larger reports, specifically more lines added;
- an author new to the project;
- a CI failure;
- the main branch;
- design-specification projects (exploratory).

Before holding size fixed, reports with a test file get more comments, not fewer; with size and the other predictors held fixed, they get fewer once commented (RR 0.67), and this does not hold with project fixed effects. Half of all closed reports get no review comment.

### Threats to validity
- **Construct validity:**
  - Discussion outside Gerrit (IRC, mailing lists, meetings) is not observed, so the counts are a lower bound.
  - CI commands are left out whole; one of them (`#1016366`) also contained review text.
  - At least 76 comments that are not commands still discuss CI failures.
  - 159 comments from people's accounts carry AI-tool markers (`KIRO…:`, `KIRO-holistic`, `Automated review (`) and are counted as comments by people.
  - Counting AI reviewers adds 1,545 comments, mostly on reports written by the AI coding agent.
  - The core-file measure (change frequency) differs from the defect-based "risky files" of Thongtanunam et al. (2015).
  - The DNM rule looks only at the title.
- **"Several" cut-offs:** the cut-offs and the H3b short-message cut-off come from the data, and were set again on all 4,202 reports after the first results.
- **Internal validity:** the associations are observational. For example, a CI failure and more comments can both come from a harder change, or from a report that stayed open longer. Two small subgroup models (open > 365 days, H4 and H8) could not be fitted because of quasi-complete separation.
- **Not tested:** H5 needs its own hand labelling and is left for future work.
- **External validity:** a single month may not represent others. It includes AI coding and review agents (`Sword Nimi`, `Archon`, `teim-ci`) whose way of working may differ from other projects.

---

## References

- **Bacchelli, A., & Bird, C. (2013).** *Expectations, Outcomes, and Challenges of Modern Code Review.* ICSE 2013, pp. 712–721.
- **Brus, Y., Maipradit, R., Barr, E. T., & McIntosh, S. (2025).** *Rechecking Recheck Requests in Continuous Integration: An Empirical Study of OpenStack.* ASE 2025.
- **Golzadeh, M., Decan, A., Legay, D., & Mens, T. (2021).** *A Ground-Truth Dataset and Classification Model for Detecting Bots in GitHub Issue and PR Comments.* Journal of Systems and Software, 175, 110911.
- **Holm, S. (1979).** *A Simple Sequentially Rejective Multiple Test Procedure.* Scandinavian Journal of Statistics, 6(2), 65–70.
- **Kovalenko, V., & Bacchelli, A. (2018).** *Code Review for Newcomers: Is It Different?* CHASE 2018, pp. 29–32.
- **Maipradit, R., Wang, D., Thongtanunam, P., Kula, R. G., Kamei, Y., & McIntosh, S. (2023).** *Repeated Builds During Code Review: An Empirical Study of the OpenStack Community.* ASE 2023.
- **OpenStack Project Team Guide.** *How to Handle Test Failures.* https://docs.openstack.org/project-team-guide/testing.html
- **Rigby, P. C., & Bird, C. (2013).** *Convergent Contemporary Software Peer Review Practices.* ESEC/FSE 2013, pp. 202–212.
- **Thongtanunam, P., McIntosh, S., Hassan, A. E., & Iida, H. (2015).** *Investigating Code Review Practices in Defective Files: An Empirical Study of the Qt System.* MSR 2015, pp. 168–179.
- **Thongtanunam, P., McIntosh, S., Hassan, A. E., & Iida, H. (2017).** *Review Participation in Modern Code Review: An Empirical Study of the Android, Qt, and OpenStack Projects.* Empirical Software Engineering, 22(2), 768–817.
- **Zeileis, A., Kleiber, C., & Jackman, S. (2008).** *Regression Models for Count Data in R.* Journal of Statistical Software, 27(8), 1–25.
