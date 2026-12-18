# OpenDev code review comments

Why do some reports on [OpenDev](https://review.opendev.org) receive several code
review comments? This repository studies Gerrit changes closed in November 2026.

**Status:** in progress.

- [DECISIONS.md](DECISIONS.md): study decisions, with reasons and open points, and the hypotheses
- [docs/analysis_plan.md](docs/analysis_plan.md): how each hypothesis is tested
- [ai_sessions/](ai_sessions/): AI assistant prompts and trajectories

## Running the sample

Uses only the Python standard library (tested with Python 3.9). Run from the repository root:

```bash
python3 scripts/download_sample.py
python3 scripts/label_sample.py
python3 -m unittest discover tests
```

1. The first command finds all changes closed in November 2026 and saves 50 of them to
   `data/raw/sample/`. The seed is fixed, but if a change is reopened or closed again
   later, the list and therefore the sample can differ.
2. The second writes `data/sample/changes.csv` (one row per change, with counts) and
   `data/sample/comments.csv` (one row per comment, with its Gerrit ID and link).
3. The third tests the rules for closing time, bots, authors, message text and emails.

## The whole month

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
   (report), with its counts and every comment and message, oldest first, including CI
   results from bots. Each comment has its link, author, labels (`is_bot`, `by_author`,
   `not_review`), file, line, patch set and the comment it replies to. Emails are removed.
   Read it with `json.load(gzip.open("data/november/discussions.json.gz", "rt"))`.
4. The fourth draws `figures/comment_distribution.png` for the changes in the primary
   analysis. Add `--all` to draw `figures/comment_distribution_all.png` for every change,
   or `--total` to draw `figures/comment_distribution_total.png` for the unfiltered total
   comment counts across all 4,202 reports without separating human, author, or bot
   comments. It needs the packages in `requirements.txt`, installed in a local environment:

   ```bash
   python3 -m venv .venv
   .venv/bin/pip install -r requirements.txt
   ```

`changes.csv` gives counts for all comments, raw human comments (leaving out bots and
the change's own author), and primary human review comments (also leaving out change-level
CI commands such as "recheck" and exact double posts). Inline and change-level
comments are separate columns.

## File rules and checks of the labels

```bash
python3 scripts/file_rules.py
python3 scripts/make_audit.py
python3 scripts/make_audit_page.py
python3 scripts/make_bot_accounts.py
python3 scripts/make_ai_candidates.py
python3 scripts/make_h3b_sample.py
python3 scripts/download_history.py
python3 scripts/build_variables.py
python3 scripts/clone_repos.py
python3 scripts/build_core_files.py
python3 scripts/make_variables_check.py
python3 scripts/make_label_pages.py
```

1. `file_rules.py` reports which files match the generated/vendored, test-file, and
   no-code rules for H1 and H3a without reading comment counts.
2. `make_audit.py` draws a blind stratified sample of 200 comments into
   `data/november/audit_200.csv` (saving the key outside Git in
   `data/raw/november/audit_key.csv`), and `make_audit_page.py` builds the offline
   labelling page `data/november/audit_200.html`. The rows are shuffled; the first 50
   are labelled by hand.
3. `make_bot_accounts.py` lists every account with a comment labelled bot in
   `data/november/bot_accounts.csv`, with the reason, a link to its public Gerrit
   account record and one example comment, for checking each account by hand.
4. `make_ai_candidates.py` lists reviewer comments that mention AI without a fixed AI
   marker, in `data/november/ai_m3_candidates.csv`, to find comments that say an AI tool
   wrote them.
5. `make_h3b_sample.py` draws 50 random first-patch-set commit messages (fixed seed) into
   `data/november/h3b_sample_50.csv`, for checking the H3b rule by hand.
6. `build_variables.py` writes `data/november/variables.csv`: one row per change with the
   variables for H1, H2, H3, H7 and H8 (size, test files, commit message, Zuul results,
   time to first human review) and the controls (project, branch, status, days open).
   `make_variables_check.py` draws 5 of them (fixed seed) for checking by hand.
   `download_history.py` first counts each author's earlier closed changes for H6 (saved
   in `data/raw/november/history/`).
   `clone_repos.py` makes blobless clones of the 46 projects with at least 20 changes
   (about 0.5 GB in `data/raw/repos/`, not in Git), and `build_core_files.py` writes the
   H4 core-file measures to `data/november/core_files.csv`, with 5 changes to check by
   hand in `h4_check_5.csv`.
7. `make_label_pages.py` builds an offline labelling page next to each of these CSV
   files (`bot_accounts.html`, `ai_m3.html`, `h3b_sample_50.html`, `variables_check_5.html`). Answers are saved in
   the browser; "Export CSV" downloads them to put back in `data/november/`.
