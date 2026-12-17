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
.venv/bin/python scripts/plot_distribution.py
```

1. The first command saves every change closed in November 2026, with its comments and
   messages, to `data/raw/november/` (not in Git). It then writes `changes.csv` and
   `comments.csv` to `data/november/`. If it is interrupted, run it again to continue.
2. The second saves every patch set of those changes, with its files and commit message,
   to `data/raw/november/revisions/`.
3. The third draws `figures/comment_distribution.png` for the changes in the primary
   analysis. Add `--all` to draw `figures/comment_distribution_all.png` for every change. It needs the packages in
   `requirements.txt`, installed in a local environment:

   ```bash
   python3 -m venv .venv
   .venv/bin/pip install -r requirements.txt
   ```

`changes.csv` gives each count twice: all comments, and human comments, which leave out
bots and the change's own author. Inline and change-level comments are separate columns.
