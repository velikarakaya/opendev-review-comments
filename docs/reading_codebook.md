# Codebook for reading the discussions (exploratory)

> **Change, 2026-12-20 (Veli's decision, DECISIONS.md "Reading: Veli's own labels are used"):**
> Veli read the reports and labelled each **report** once (main topic; y/n for asks_tests,
> asks_why, mentions_ci, meaning at least one reviewer comment does so), using the definitions
> below. Claude's comment-level coding and the blind 20% check below were dropped.

Decided by Veli on 2026-12-20, after the main results; see DECISIONS.md, "Reading discussions".
This codebook was fixed and committed **before any comment was coded**.

## Which reports and comments

- **Top 20:** the 20 reports with the most review comments (`comment_count`).
- **Comparison 20:** 20 reports drawn at random (seed 2026) from those with 2–10 review comments.
- **Comments coded:** every counted review comment on those 40 reports (`comment_kind`
  `human_review` or `ai_review`): written by a reviewer who is not the author.
- **Check:** a random 20% of the coded comments (seed 2026) is labelled blind by Veli on the
  labelling page. Agreement is reported as Cohen's kappa, for the topic and for each yes/no code.

Selection: `scripts/draw_reading.py`. Coding: `data/november/reading_codes.csv`.

## Topic: what the comment is about (one per comment)

| Code | Topic | Includes |
|---|---|---|
| D | Design | the approach, architecture or scope; alternatives; interfaces, APIs, data model, configuration options; how a feature should behave; whether to do it at all |
| B | Correctness | bugs, edge cases, error handling, logic, security or performance of the code or text as written |
| T | Tests | tests or test coverage: asking for them, about them, or reviewing test code |
| X | Documentation and wording | docs, release notes, commit message, code comments, typos, grammar |
| S | Style | naming, formatting, layout, small clean-ups (nits) with no effect on behaviour |
| P | Process | rebase, dependencies between changes, backports, CI jobs and rechecks, blueprints or bug trackers, who should review |
| A | Acknowledgement only | "LGTM", "thanks", "done", a vote note with no content |
| O | Other or cannot tell | |

If a comment covers several topics, code the one that takes most of its text; if equal, the
first in the table above.

## Content codes (yes/no, independent of the topic)

- **asks_tests:** asks the author to add, change or run tests, or asks whether a test covers the
  case.
- **asks_why:** asks the author to justify the change or the way it is done ("why is this
  needed?", "why not X?", "what is the use case?"). A request to change something, without
  asking for a reason, is not asks_why.
- **mentions_ci:** refers to a CI job, a CI result or failure, a log from CI, or a recheck.

## What is compared (stated before reading)

All of this is **exploratory**, on 40 reports; it describes, it does not test.

- **E3 design uncertainty:** in the top 20, a larger share of review comments has topic D than in
  the comparison 20; and more of the top 20 reports have D as their most frequent topic
  (ignoring A and O).
- **H3a content:** the share of comments with asks_tests on reports without a test file in
  patch set 1, against reports with one (code reports only).
- **H3b content:** the share with asks_why on reports with a short message and no bug link,
  against the others.
- **H7 content:** on reports where CI failed, the share of comments with mentions_ci.

Shares are given per group with the number of comments and of reports, since comments from one
report are not independent.
