# OpenDev code review comments

Why do some reports on [OpenDev](https://review.opendev.org) receive several code
review comments? This repository studies Gerrit changes closed in November 2026.

**Status:** in progress. So far only a random sample of 50 changes has been downloaded.

- [DECISIONS.md](DECISIONS.md): study decisions, with reasons and open points
- [ai_sessions/](ai_sessions/): AI assistant prompts and trajectories

## Running the sample

Requires Python 3.12 and no extra packages. Run from the repository root:

```bash
python3 scripts/download_sample.py
python3 scripts/label_sample.py
python3 -m unittest discover tests
```

1. The first command finds all changes closed in November 2026 and saves 50 of them to
   `data/raw/sample/`. The seed is fixed, but if a change is reopened or closed again
   later, the list and therefore the sample can differ.
2. The second labels every comment and writes `data/sample/changes.csv` (one row per
   change) and `data/sample/comments.csv` (one row per comment or message).
3. The third tests the closing-time and labelling rules.
