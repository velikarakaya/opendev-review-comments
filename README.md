# OpenDev code review comments

Why do some reports on [OpenDev](https://review.opendev.org) receive several code
review comments? This repository studies Gerrit changes closed in November 2026.

**Status:** in progress.

- [DECISIONS.md](DECISIONS.md): study decisions, with reasons and open points, and the hypotheses
- [docs/analysis_plan.md](docs/analysis_plan.md): how each hypothesis is tested
- [ai_sessions/](ai_sessions/): AI assistant prompts and trajectories

## The whole month

The scripts use only the Python standard library (tested with Python 3.9), except the
plots. Run them from the repository root. `scripts/gerrit.py` (Gerrit API and the closing
window) and `scripts/comment_rules.py` (how each comment is labelled and counted) are
imported by the others and are not run on their own.

```bash
python3 scripts/download_all.py
python3 scripts/download_revisions.py
python3 scripts/export_discussions.py
.venv/bin/python scripts/plot_distribution.py
```

1. The first command saves every change closed in November 2026, with its comments and
   messages, to `data/raw/november/` (not in Git). It then writes `changes.csv` and
   `comments.csv` to `data/november/`. If it is interrupted, run it again to continue.
2. The second saves every patch set of those changes, with its files and commit message,
   to `data/raw/november/revisions/`.
3. The third writes `data/november/discussions.json.gz`: the discussion of every change
   (report), with its counts (`comment_count` is the review comment count, `comments` in
   `changes.csv`) and every comment and message in `comments`, oldest first, including CI
   results from bots. Each comment has its link, author, labels (`is_bot`, `by_author`,
   `not_review`), file, line, patch set and the comment it replies to. Emails are removed.
   Read it with `json.load(gzip.open("data/november/discussions.json.gz", "rt"))`.
4. The fourth draws `figures/comment_distribution.png`: the review comments per report
   (the `comments` column) for all 4,202 reports, and
   `figures/comment_concentration.png`: how unequal the counts are (Lorenz curve with the
   Gini, and the share of reports with at least k comments on log scales). Add `--total` to draw `figures/comment_distribution_total.png` for the unfiltered total
   comment counts across all 4,202 reports without separating human, author, or bot
   comments. It needs the packages in `requirements.txt`, installed in a local environment:

   ```bash
   python3 -m venv .venv
   .venv/bin/pip install -r requirements.txt
   ```

`changes.csv` gives, per change, all comments and each of the five kinds (human review,
automated review, author replies, CI status, CI commands). **`comments` is the count used in
the figures and every test: comments by reviewers who are people, not the change's author**
(as Thongtanunam et al., EMSE 2017). `comments_bots_author` adds review bots and the
author's replies (a sensitivity check). Not counted: CI status (bots reporting test runs) and CI commands (`ci_commands`: "recheck",
"reverify", "regate", "check experimental" and "run-..." typed by people to run CI again). `human_comments` leaves out bots, the change's
own author and CI commands;
`review_comments` is human plus automated review. Inline and
change-level comments are separate columns. `comments_tab` must equal Gerrit's own
comment count; `download_all.py` prints the changes where it does not (none).

## File rules and checks of the labels

```bash
python3 scripts/file_rules.py
python3 scripts/make_bot_accounts.py
python3 scripts/make_h3b_sample.py
python3 scripts/download_history.py
python3 scripts/build_variables.py
python3 scripts/clone_repos.py
python3 scripts/build_core_files.py
python3 scripts/make_variables_check.py
.venv/bin/python scripts/draw_cases.py
python3 scripts/label_server.py
python3 scripts/check_hand_labels.py
.venv/bin/python scripts/check_ci_commands.py
python3 scripts/make_decision_list.py
python3 -m unittest discover tests
```

1. `file_rules.py` reports which files match the generated/vendored, test-file, and
   no-code rules for H1 and H3a without reading comment counts.
2. `make_bot_accounts.py` lists every account with a comment labelled bot in
   `data/november/bot_accounts.csv`, with the reason, a link to its public Gerrit
   account record and one example comment. The 10 accounts whose name does not look
   automated are also written to `bot_accounts_check.csv`, for checking by hand.
3. `make_h3b_sample.py` draws 50 random first-patch-set commit messages (fixed seed) into
   `data/november/h3b_sample_50.csv`, for checking the H3b rule by hand.
4. `build_variables.py` writes `data/november/variables.csv`: one row per change with the
   variables for H1, H2, H3, H7 and H8 (size, test files, commit message, Zuul results,
   time to first human review) and the controls (project, branch, status, days open).
   `make_variables_check.py` draws 5 of them (fixed seed) for checking by hand.
   `download_history.py` first counts each author's earlier closed changes for H6 (saved
   in `data/raw/november/history/`).
   `clone_repos.py` makes blobless clones of the 46 projects with at least 20 changes
   (about 0.5 GB in `data/raw/repos/`, not in Git), and `build_core_files.py` writes the
   H4 core-file measures to `data/november/core_files.csv`, with 5 changes to check by
   hand in `h4_check_5.csv`.
5. `label_server.py` serves one page with a tab for each hand check (bot accounts,
   variables, H3b messages, H4 core files) at http://127.0.0.1:8770, on this computer
   only. Every label and note is saved at once to `data/november/hand_checks.json`.
   Stop it with Ctrl+C.
6. `check_hand_labels.py` compares the labels in `hand_checks.json` with the rules and
   prints the agreement (with Cohen's kappa for H3b).
7. The tests check the rules for closing time, bots, authors, message text, emails and
   file types.

## Hypothesis tests

```bash
.venv/bin/python scripts/analyse.py
```

Runs the tests fixed in DECISIONS.md and writes `results/`. Every table is made for the
4,202 changes (D03) and again for merged, abandoned, and open <=30, 31-365 and >365
days (the `group` column):
`tests.csv` (one Spearman test per hypothesis on `comments`, Holm over the 6
confirmatory tests; with review bots and author replies is a sensitivity check), `thresholds.csv` (each predictor at the "several" cut-offs taken from
the data: above the median, top quarter, top tenth and top 5%; descriptive), `models.csv` (hurdle models: a logit for any comment, then a zero-truncated
negative binomial for how many, standard errors clustered by project; the main model, H4 and
H8), `h2.csv` and `comment_groups.csv` (the counted comments by kind).

```bash
PYTHONPATH=scripts .venv/bin/python scripts/sensitivity.py
```

Repeats the 6 confirmatory tests under every other sensitivity analysis in DECISIONS.md
(all 4,202 changes, final patch set, inline only, including CI commands, master/main only,
YAML as code, H4 with any file or "touches any core file", H6 OpenDev-wide, H7 failed on
the final patch set) and the main model
as a plain negative binomial and with project fixed effects. Writes
`results/sensitivity.csv`: each estimate next to the primary one, with whether the
direction is the same and whether p < 0.05.

```bash
PYTHONPATH=scripts .venv/bin/python scripts/plot_hypotheses.py
.venv/bin/python scripts/make_results_page.py
```

`plot_hypotheses.py` draws one figure per hypothesis (`figures/h1.png` to `h8.png`, none
for H5, which is a case study), and `e1.png` and `e2.png` for the two exploratory questions
added after the first results (lines added against deleted; design specification
projects). Each bar is the share of reports with 2 or more review comments in one group,
with the group's median and number of reports.

Builds `results/overview.html`, one simple offline page: the data, the distribution of
review comments per report, the hypotheses and the result of each in words, read from
`data/november/`, `results/` and DECISIONS.md. Run it after the two scripts above.

## Case studies

`scripts/draw_cases.py` draws the cases by fixed rules and a fixed seed, so none is chosen
by hand. `data/november/cases.csv` holds 2 reports per hypothesis, H1 to H8 (16 in all):
one that fits (the situation the hypothesis describes, with 5 or more review comments)
and one that goes against it (the same situation, with none). For H5 the situation is a
review-bot line comment: it fits when a person replied to one, and goes against when no
one did. `data/november/h5_bot_comments.csv` holds 20 bot review comments for H5 (7 Archon,
7 teim-ci and 6 Zuul) with the replies by people in each thread. They are read in tabs 5
to 7 of `label_server.py`; tab 6 hides the replies, so each bot comment is judged before
its replies are read. The cases are also listed in section 7 of `results/overview.html`.

