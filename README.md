# OpenDev Code Review Comments (November 2026)

Why do certain code review reports on [OpenDev](https://review.opendev.org) receive several code review comments? This repository collects, cleans, visualizes, and empirically analyzes all **4,202 Gerrit changes closed in November 2026** across 435 OpenDev projects.

- **[REPORT.md](REPORT.md):** Short report (about 1,000 words): data, counting rule, distribution, confirmatory results and case studies
- **[APPENDIX.md](APPENDIX.md):** The detail behind the report: all hypotheses, the full findings table, sensitivity checks, the H7 control, the exploratory design-specification result (E2), all ten cases and all limits
- **[DECISIONS.md](DECISIONS.md):** Complete timestamped decision log, hypotheses documented before testing, and literature justifications
- **[docs/analysis_plan.md](docs/analysis_plan.md):** Statistical testing plan, documented before testing
- **[results/overview.html](results/overview.html):** Self-contained offline results dashboard
- **[data/november/discussions.json.gz](data/november/discussions.json.gz):** Compressed JSON archive of all 4,202 closed reports and their discussions (10 MB, emails redacted)
- **[ai_sessions/](ai_sessions/):** AI assistant prompts and session trajectories (Claude Code and Antigravity; see its README)

---

## Setup

Python **3.9+** is required. Data-collection and rule scripts use only the Python standard library; plotting and statistical modeling scripts use the packages pinned in `requirements.txt`. Run all commands from the repository root:

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

`scripts/gerrit.py` (Gerrit REST API & UTC closure window) and `scripts/comment_rules.py` (bot, author, and CI-command classification) are shared modules imported by the runnable scripts below.

---

## Step 1 — Download Data & Export Compressed Discussion Archive

```bash
python3 scripts/download_all.py
python3 scripts/download_revisions.py
python3 scripts/export_discussions.py
python3 scripts/record_collection_time.py
```

1. `download_all.py` downloads every Gerrit change strictly closed in `[2026-11-01, 2026-12-01)` UTC (3,554 merged + 648 abandoned = 4,202 reports) with all comments and change messages to `data/raw/november/` (excluded from Git; resumable if interrupted), then builds `data/november/changes.csv` and `data/november/comments.csv` and verifies zero mismatches against Gerrit's `total_comment_count`.
2. `download_revisions.py` downloads all patch sets (files and commit messages) to `data/raw/november/revisions/` so predictors can be measured on Patch Set 1 before review begins.
3. `export_discussions.py` writes `data/november/discussions.json.gz`—every report's counts and chronological discussion (with emails redacted). Inspect it with:
   ```bash
   python3 -c 'import gzip, json; d = json.load(gzip.open("data/november/discussions.json.gz", "rt")); print(len(d), d[0]["change"], d[0]["comment_count"])'
   ```
4. `record_collection_time.py` writes `data/november/collection.json`: when each part was downloaded, taken from the saved files' modification times (the logs have no timestamps). This run: change list and comments 2026-12-17 19:13–20:16 UTC, messages 21:19 UTC, patch sets 22:13–22:18 UTC; file histories 2026-12-18 07:24–08:21 UTC.

### Comment Counting Definition (`changes.csv`)
Following Thongtanunam et al. (EMSE 2017), Maipradit et al. (ASE 2023), and Brus et al. (ASE 2025):
- **`comments` (primary count):** Written comments by reviewers who are not the change's author/patchset uploader: **people** and **AI code reviewers** (`Archon`, `teim-ci`). Not counted: Zuul linter lines, author replies, CI build results and CI trigger commands (`recheck`, `reverify`, `regate`, `check experimental`, `run-*`).
- **`comments_people`:** People only (sensitivity check `people only, no AI reviewers`).
- **`comments_bots_author`:** Adds Zuul linter lines and author replies (sensitivity check `with linters and author replies`).
- **`ci_commands` & `ci_status`:** Tracked separately and excluded from the primary count (`including CI commands` is evaluated as a sensitivity check).

---

## Step 2 — Clean, Verify Rules & Visualize Comment Distribution

```bash
.venv/bin/python scripts/plot_distribution.py
.venv/bin/python scripts/plot_distribution.py --total
python3 -m unittest discover tests
```

- `plot_distribution.py` generates:
  - `figures/comment_distribution.png` — reviewer comment counts across all 4,202 reports grouped by the empirical "several" cut-offs (`0`, `1–2`, `3–6`, `7–10`, `11+`).
  - `figures/comment_concentration.png` — Lorenz curve (Gini = 0.80; top 5% get 50% of comments) and log-log complementary cumulative tail.
  - `figures/comment_projects.png` — for the 15 projects with the most reports, the share of each project's reports in each comment group.
- Adding `--total` draws `figures/comment_distribution_total.png` for the unfiltered raw counts across all 4,202 reports.
- `python3 -m unittest discover tests` runs 24 unit tests covering closure windows, bot/CI-command rules, author rules, email redaction, and file classification.

---

## Step 3 — Build Predictors, Run Hypothesis Tests & Sensitivity Checks

```bash
python3 scripts/file_rules.py
python3 scripts/make_bot_accounts.py
python3 scripts/make_h3b_sample.py
python3 scripts/download_history.py
python3 scripts/build_variables.py
python3 scripts/clone_repos.py
python3 scripts/build_core_files.py
python3 scripts/make_variables_check.py
.venv/bin/python scripts/analyse.py
PYTHONPATH=scripts .venv/bin/python scripts/sensitivity.py
PYTHONPATH=scripts .venv/bin/python scripts/plot_hypotheses.py
PYTHONPATH=scripts .venv/bin/python scripts/plot_models.py
```

1. **Predictor & audit builders:** `file_rules.py` (generated/test/no-code file rules), `make_bot_accounts.py` (all 81 bot/agent accounts), `make_h3b_sample.py` (50-message H3b audit), `download_history.py` (author prior-change counts for H6), `build_variables.py` (`data/november/variables.csv`), and `clone_repos.py` + `build_core_files.py` (blobless clones of the 46 projects with 20+ reports to compute 12-month core-file churn for H4).
2. **`analyse.py`:** Runs Spearman rank tests (Holm–Bonferroni over the 6 confirmatory tests), descriptive "several" threshold tables, two-part hurdle models (logit + zero-truncated negative binomial, SEs clustered by project), H2 density comparisons, and comment-group breakdowns—for all 4,202 reports and separately by status (`merged`, `abandoned`) and age (`<=30`, `31-365`, `>365` days)—writing `results/*.csv`.
3. **`sensitivity.py`:** Repeats the 6 confirmatory tests across all sensitivity specifications (`without bots, AI agent and DNM (3,413)`, `people only, no AI reviewers`, `with linters and author replies`, `including CI commands`, `final patch set`, `inline comments only`, `master/main only`, `YAML as code`, `H4 any file`, `H4 touches any core file`, `H6 OpenDev-wide`, `H7 failed on final patch set`, plain NB, project fixed effects, and an H7 control model holding the number of patch sets and time open fixed), writing `results/sensitivity.csv`.
4. **`plot_hypotheses.py`:** Generates `figures/h1.png`–`h8.png`, `e1.png`, and `e2.png`.
5. **`plot_models.py`:** Refits the main hurdle model and the H7 control model, checks the estimates against `results/models.csv` and `results/sensitivity.csv`, and draws `figures/models.png` (odds ratios and rate ratios with 95% CIs, both models side by side).

---

## Step 4 — Case Studies, Hand Checks & Offline Overview

```bash
.venv/bin/python scripts/draw_cases.py
.venv/bin/python scripts/check_ci_commands.py
.venv/bin/python scripts/make_results_page.py
python3 scripts/make_decision_list.py
python3 scripts/label_server.py
python3 scripts/check_hand_labels.py
python3 scripts/draw_reading.py
.venv/bin/python scripts/analyse_reading.py
PYTHONPATH=scripts python3 scripts/reading_agreement.py
```

- `draw_cases.py` chooses 16 cases by a written rule (no hand picking, no randomness) into `data/november/cases.csv`: per hypothesis, the most typical report with 2 or more comments by people in its situation, and the report in the same situation with no comment by a person that is closest in size (the cases were labelled before AI reviewers were counted, so the rule runs on the people-only count). REPORT.md uses the 10 cases of the confirmatory hypotheses. It also samples 20 bot comments for H5 (seed `20261223`, `data/november/h5_bot_comments.csv`).
- `check_ci_commands.py` lists the comments by people that start with a CI command but carry more text (left out of the count whole) in `data/november/ci_commands_check.csv`.
- `make_results_page.py` builds `results/overview.html`.
- `label_server.py` serves the local inspection UI at `http://127.0.0.1:8770` (saving labels and notes to `data/november/hand_checks.json`). `check_hand_labels.py` computes agreement and Cohen's $\kappa$.
- `make_decision_list.py` writes `data/november/decision_list.csv`, the list of analysis decisions shown on the hand-check page.
- **Reading 40 discussions (exploratory, APPENDIX.md A8):** `draw_reading.py` draws the 20 most-discussed reports and 20 random reports with 2–10 comments (seed 2026) and writes their 1,676 review comments to `data/november/reading_comments.csv`, plus a blind 20% (`reading_check.csv`, tabs 9 and 10 of the hand-check page). The hand codes, made with [docs/reading_codebook.md](docs/reading_codebook.md), are in `data/november/reading_codes.csv`. `analyse_reading.py` writes `results/reading_topics.csv`, `reading_reports.csv` and `reading_content.csv`; `reading_agreement.py` computes Cohen's $\kappa$ against the blind labels.

---

## AI Assistance

Two AI assistants were used: Claude Code throughout (data collection, rules, analysis, figures, report) and Antigravity (an independent comparison, an audit of the analysis, and a first draft of REPORT.md and README.md). Their prompts and trajectories are in [`ai_sessions/claude_code/`](ai_sessions/claude_code/) and [`ai_sessions/antigravity/`](ai_sessions/antigravity/), each with `prompts.md` (every prompt typed), `trajectory.md` (prompts, replies, tool calls and shortened results) and `session.jsonl.gz` (the full transcript). They are exported, with emails removed, by:

```bash
REDACT="word1,word2" python3 scripts/export_ai_sessions.py
REDACT="word1,word2" PYTHONPATH=scripts python3 scripts/export_antigravity_session.py
```
