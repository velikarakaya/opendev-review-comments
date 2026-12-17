# Analysis plan for the hypotheses (2026-12-18)

Status: decisions made by Veli on 2026-12-18, recorded word for word in "Decisions"
below. Where they and the option lists differ, the decisions apply. The hypotheses are copied word for word; nothing in them has been changed.

The option lists further down were the questions; the answers are in "Decisions". A few
points the answers leave open are listed in "Open questions", with counts from the data.

## Decisions (Veli, 2026-12-18)

```text
GLOBAL
G1: human_comments excludes bot accounts, the author's own replies, CI
    commands ("recheck", "run-..."), and one-word acknowledgements
    ("Done", "Acknowledged"). Primary = this count. Sensitivity = raw count.
G2: Use total comments (inline + change-level) as main outcome. Repeat each
    test for inline comments only.
G3: For each hypothesis, primary test is Spearman on the counts. Also show
    group comparisons at thresholds 2, 3, 4, 5, 6+ (medians and effect size,
    not only p-values). Fit one multivariable negative binomial or hurdle
    model with project as a control.
G4: Confirmatory: H1, H3, H4, H6, H7 (Holm correction per hypothesis family).
    Exploratory: H2, H5, H8 (no correction, reported as exploratory).
G5: Primary analysis excludes changes with "DNM"/"do not merge" in the title
    and changes authored by AI agents (identified by account, not by comment
    outcome). Sensitivity run on all 4,202. Report the AI-agent changes in a
    separate short paragraph.
G6: Merged and abandoned together; repeat for merged only.

HYPOTHESES
H1: Measure size at the FIRST patch set (primary) and the final patch set
    (sensitivity). Lines and files tested separately, then both in the model
    (log-transformed). Exclude generated/vendored files by a pattern list
    (translations .po/.pot, lock files, generated code, vendor dirs). Print
    the list and how many changes it affects, then wait for my approval.
H2: "Very small" vs "medium" defined by quantiles (smallest 25% vs middle
    50%). Include changes with 0 comments (density 0). Exclude 0-line
    changes. Because density is high for tiny changes by arithmetic alone,
    also compare raw counts and the share with at least one comment across
    size bins.
H3: Split into H3a (test files) and H3b (commit message), each tested on
    bot comments and human comments. Test file = path rule (folder test or
    tests, file name starting test_ or ending _test); propose the list, I
    will approve. For H3a, exclude changes that touch no code (only docs,
    YAML, release notes). H3b: short = lowest quartile of message length in
    words AND no linked bug/story (Closes-Bug, Related-Bug, Story, Task);
    manually check a random sample of 50 messages. Bot comments are counted
    per patch set (primary) and per change.
H4: Projects with at least 20 changes in November (46 projects). Core file =
    top decile of change frequency in that project in the 12 months before
    each change's creation. Primary measure = share of the change's files in
    the top decile; binary "touches any" as secondary.
H5: Exploratory. 20 random bot comments (fixed seed), spread across Archon,
    teim-ci and Zuul, with or without a human reply. I will write the
    definition of "ambiguous" before reading any case. Leave a placeholder.
H6: Newcomer = fewer than 3 prior changes by the author in the project,
    counting merged or abandoned changes closed before this change was
    created. Primary = project-level. Secondary = OpenDev-wide.
H7: Failing = at least one Verified -1/-2 from Zuul (primary), failure on the
    final patch set (sensitivity). Zuul only; third-party CI excluded.
H8: First human review = first human comment or vote (Code-Review +/-1,
    +/-2). Measure from the first non-WIP patch set. Control for size with a
    regression model, and add a second outcome, comments received in the
    first review round, to reduce the exposure-time effect. Changes with no
    comment or vote are excluded and the number reported.
```

### H5: definition of "ambiguous" (decided by Veli, 2026-12-18, before reading any case)

Recorded before drawing the 20 cases so the definition cannot be shaped by them.

1. **Context used to judge ambiguity:** Judge each bot comment together with the code/diff
   line (or job name/log summary) it is attached to, **before reading any human replies**,
   so the outcome does not bias the label.
2. **When a bot comment is "ambiguous":** A bot comment is **ambiguous** if a developer
   reading it with its diff/job context cannot readily tell at least one of:
   - **What is wrong:** flags a failure or issue without identifying the concrete problem
     (e.g., a generic failure notice with no failing test/error summary, or vague criticism
     without stating where/how it fails).
   - **Whether it applies to this change:** unclear whether the issue was caused by this
     patch, is a false positive, or is an unrelated CI/infrastructure flake.
   - **What action is needed:** raises a concern or warning without a clear, actionable fix
     or decision criterion.
   A bot comment is **clear (not ambiguous)** if all three are reasonably clear from the
   comment and its diff/job context. Routine status/informational posts (e.g., "Build
   succeeded", "Starting check jobs") are marked separately as **status/informational**
   rather than ambiguous.
3. **What counts as a human "follow-up question":**
   - **Primary (strict):** A human reply in the same thread (or directly referencing that
     bot comment) that asks for clarification, challenges whether the bot is right, or asks
     another human what the bot's message means (excluding pure acknowledgements or CI
     commands such as "Done", "Fixed", or "recheck").
   - **Secondary (broad):** Any human reply in the same thread, recorded alongside the
     strict count so overall engagement can be compared with clarification questions.

Cases to draw afterwards: 20 bot comments, seed fixed in advance, spread across Archon
[review agent], teim-ci and Zuul, with or without a human reply.

## Open questions (to answer before any hypothesis is tested)

Each point below can be read in more than one way. Answer with the question number, for
example `Q1: b`. Counts are from the November data.

**Q1. G1, "recheck" with a reason.** Zuul reruns CI for any comment that *starts* with
"recheck". Human comments that are only "recheck": 235. Starting with "recheck" and
followed by a reason, for example "recheck - unrelated failure": 362. One-line "run-...": 25.

- a. Exclude both (all 597)
- b. Exclude "recheck" alone only (235); keep those with a reason

**Q2. G1, acknowledgements.** Exactly "Done" or "Acknowledged": 457. Same words with other
case or a full stop: 2. Other short replies, not named in G1: "LGTM" 209, "Thanks" 71,
"+1" 12, "Thank you" 9, "Ack" 5, "Fixed" 2.

- a. Only "Done" and "Acknowledged", any case, with or without a full stop (459)
- b. a, plus a list you give

**Q3. G5, changes by other automated accounts.** G5 names AI agents. Two service bots
also own changes: OpenStack Release Bot (324, mostly requirements updates) and OpenStack
Proposal Bot (98).

- a. Exclude only AI agents
- b. Also exclude changes owned by these two bots

**Q4. G5, the AI agent's other projects.** Sword Nimi [coding agent] owns 289 changes:
254 in wandertracks and 35 elsewhere (inaugust, drizzle). Exclude all 289? (yes/no)

**Q5. G5, "DNM".** 78 titles match. One is `Revert "DNM: zuul config test"`. Exclude it too?
(yes/no)

**Q6. Which patch set** for the measures H1 does not cover: H2 size bins, H3a test files,
H3b commit message, H8 size control.

- a. First patch set, as H1 primary
- b. Final patch set
- c. First as primary and final as sensitivity, as in H1

**Q7. G3, project in the model.** 435 projects: 123 have 1 change, 266 have 2–19, 46 have
20 or more.

- a. A separate term for each project with 20 or more changes; all others pooled as "other"
- b. A term for every project
- c. Your rule

**Q8. G3, one model.** H4 covers 46 projects and H8 leaves out changes never reviewed, so
one model with every predictor would only use the changes they share.

- a. One model on the shared subset
- b. One main model with the predictors available for all changes (H1, H3, H6, H7), plus
  separate models adding H4 and H8
- c. Your rule

**Q9. G3, negative binomial or hurdle.** 53% of changes have 0 human comments. A rule
fixed before fitting, for example:

- a. Fit both, keep the one with lower AIC
- b. Hurdle, because "any comment" and "how many" may have different causes
- c. Negative binomial only

**Q10. G4, Holm families.** For example, the H1 family = Spearman for lines and for files
(2 tests). Should a family also include the inline-only repeats (G2) and the 5 threshold
comparisons (G3)?

- a. Primary Spearman tests only; everything else descriptive
- b. Everything for that hypothesis

**Q11. H4, which branch history.** 917 of 4,202 changes are not on master or main.

- a. History of the change's own branch
- b. History of master or main for all

**Q12. H8, "first review round".**

- a. Human comments and votes on the patch set that received the first human review
- b. Human comments and votes before the next patch set is uploaded
- c. Your definition

**Q13. H8, work in progress.** A change uploaded as WIP and marked ready later: start the
clock when it is marked ready? (yes/no)

**Q14. Tools.** G3 needs `statsmodels`, which is not installed. Install it, with pandas
and scipy, in a local `.venv` (already ignored by Git) and add a `requirements.txt`?
(yes/no)

## Answers to the open questions (Veli, 2026-12-18)

```text
Q1: a. Exclude every "recheck" comment, with or without a reason. A reason
    does not make it review content, it is still a CI command.
Q2: Exclude Done, Acknowledged, LGTM and Thanks, as a fixed list written in
    DECISIONS.md. Votes already record approval separately. The raw count
    stays as a sensitivity analysis.
Q3: Yes. Exclude changes by the Release Bot and Proposal Bot (identify them
    by account). They are not human-authored, same logic as the AI agent.
Q4: Yes. Exclude all AI agent changes, including the 35 outside wandertracks.
    The rule must be account-based, not project-based. Report them in a
    separate short paragraph.
Q5: Yes. Apply the rule mechanically: any title containing "DNM" is excluded,
    including Revert "DNM: ...".
Q6: First patch set is primary for H2, H3 and for the size control in H8.
    The final patch set is a sensitivity analysis.
Q7: Keep singleton projects. Use cluster-robust standard errors by project.
    Sensitivity: project fixed effects on the 46 large projects only. Add
    branch type (master/main vs stable) as a covariate.
Q8: Main model for H1, H2, H3, H6, H7 on all projects. A separate model for
    H4 on the 46 projects, and a separate one for H8 on changes that have a
    human comment or vote.
Q9: Hurdle (two-part) model as primary: logistic for "any human comment",
    then zero-truncated negative binomial for the count. Reason: 53% zeros
    are a different process (no review happened). Plain negative binomial is
    a sensitivity analysis. Decided on substantive grounds, not on fit.
Q10: One Holm family containing the primary Spearman test of each
    confirmatory hypothesis: H1 lines, H1 files, H3a, H3b, H4, H6, H7
    (7 tests). The threshold comparisons (2, 3, 4, 5, 6+) are descriptive:
    report medians and effect sizes, no p-values in the family. H2, H5, H8
    are exploratory, uncorrected.
Q11: Primary: master/main history, since "core file" is a project-level
    property and stable branches have incomplete history. Sensitivity: only
    changes targeting master/main.
Q12: First review round = the human comments attached to the first non-WIP
    patch set.
Q13: Yes. The clock starts when the change is ready for review: the first
    non-WIP patch set upload or the ready-for-review event, whichever is
    later.
Q14: Yes. Install pandas, statsmodels and scipy in a local .venv, pin
    versions in requirements.txt, and do not commit .venv.
```

Correction (Veli, 2026-12-18): Q1 was first answered "b", but its text excludes every
"recheck", which is option a. Veli confirmed that "a" is correct, and the label above
was changed from "b" to "a".

Clarifications before testing (Veli, 2026-12-18):

- **Q10 (Holm family):** 9 tests — include H3a and H3b on both `human_comments` and
  `bot_comments` (H1 lines, H1 files, H3a human, H3a bot, H3b human, H3b bot, H4, H6, H7).
- **Q12 (H8 first review round):** Human comments attached to the patch set that received
  the first human review (rather than strictly the first non-WIP patch set).
- **Q8 (H1 + H2 in the main model):** Keep H1 (`log1p(lines)` and `log1p(files)`) in the
  main regression model; evaluate H2 separately via its size-bin/quantile comparisons.
- **H3b (commit-message word count):** Strip git trailers (`Change-Id:`, `Signed-off-by:`,
  `Co-Authored-By:`, `Closes-Bug:`, `Related-Bug:`, `Story:`, `Task:`, `Depends-On:`,
  `Cherry-picked from`, etc.) before counting words, and count subject + body words.

## Data we already have

- 4,202 changes closed in November 2026: 3,554 merged, 648 abandoned, in 435 projects.
  46 projects have 20 or more changes, covering 2,582 changes.
- For each change: owner, project, branch, creation time, closing time, number of patch
  sets, lines inserted and deleted (final patch set only), status.
- Every comment and message, with author, date, patch set, and whether it is inline,
  change-level, human, bot or by the author.
- Votes appear in the messages: 4,128 changes have a Verified vote, and 1,602 got a
  Verified-1 or -2 at some point.

Not downloaded yet: the list of files changed, the commit message, data on earlier
changes and file history.

## Decisions for all hypotheses

**G1. Which count is "human comments"?** Currently 9,133. It includes about 650 comments
starting with "recheck" and about 460 that only say "Done" or "Acknowledged".

- a. Keep as now
- b. Leave out comments that only start a CI run ("recheck ...", "run-...")
- c. Leave out both CI commands and one-word replies
- d. Use a and c, and report whether results differ

**Decision G1: see Decisions above.**

**G2. Inline and change-level comments**

- a. Use the total only
- b. Use the total, and repeat each test for inline comments alone
- c. Choose per hypothesis

**Decision G2: see Decisions above.**

**G3. How to test.** Already decided: thresholds of 2, 3, 4, 5 and 6+ human comments.
Options for what to compare:

- a. Groups only: changes at or above each threshold against those below
- b. a, plus a rank correlation (Spearman) on the counts themselves, which uses no threshold
- c. b, plus a regression model where a control is needed (H8 asks for one)

For every comparison, report the size of the difference (for example medians and an
effect size), not only a p-value.

**Decision G3: see Decisions above.**

**G4. Many tests.** 8 hypotheses × 5 thresholds × possibly 2 counts gives over 80 tests,
and some will look significant by chance.

- a. Correct p-values (for example Holm or Benjamini-Hochberg)
- b. Mark each hypothesis as confirmatory or exploratory, and correct only the confirmatory ones
- c. No correction; report effect sizes and say that results are descriptive

**Decision G4: see Decisions above.**

**G5. Which changes to include**

- a. All 4,202
- b. Leave out changes with "DNM" or "do not merge" in the title, which are test patches
  (for example 982998: 139 comments, none human)
- c. Also leave out changes whose author is an AI agent (the wandertracks projects: 254
  changes, 0.1 human comments each)
- d. Run with all, and repeat with b and c to see whether results change

**Decision G5: see Decisions above.**

**G6. Merged and abandoned**

- a. Together
- b. Together, and repeat for merged only

**Decision G6: see Decisions above.**

## The hypotheses

### H1 (size)

> changes with more lines changed and more files changed get more human_comments.

**Data:** lines changed are available. Median 32 lines; 90% have 456 or fewer; maximum
225,162. Files changed: not downloaded yet (one search, a few minutes).

**Risk:** the line count is from the final patch set, after review. Comments can make a
change grow or shrink, so size measured after review is partly caused by the comments.

**Decision H1-a: which version of the change to measure**

- a. Final patch set (available now)
- b. First patch set, before any review (needs one request per change, about 1.5 hours)
- c. Both, to see whether results differ

**Decision H1-b: lines and files together or separately**

- a. Two separate tests
- b. One combined size measure

**Decision H1-c: generated or vendored files** (lock files, translations, generated code)
can add thousands of lines that nobody reviews.

- a. Count every file
- b. Leave out files matching a list of patterns you approve

### H2 (small changes)

> very small changes have a higher comment density (human_comments per changed line)
> than medium-sized changes.

**Data:** available. 1,061 changes have 5 or fewer lines; 8 have 0 lines (only file
renames or mode changes), where density cannot be calculated.

**Risk:** dividing by a small number makes density high by construction. One comment on
a 1-line change gives density 1.0; one comment on a 100-line change gives 0.01. The
result may come from the arithmetic, not from reviewer behaviour.

**Decision H2-a: "very small" and "medium-sized"**

- a. Fixed line counts, for example 1–5 lines against 50–200 lines (you choose the numbers)
- b. Quantiles, for example the smallest 25% against the middle 50%

**Decision H2-b: changes with 0 human comments**

- a. Include them (density 0)
- b. Only changes with at least one human comment

**Decision H2-c: changes with 0 lines** (8 changes): leave out, or count them as 1 line?

### H3 (tests and explanation)

> changes with no test files in the diff, or with a short commit message lacking
> rationale (no explanation of why, no linked bug), get more bot_comments and more
> human_comments.

**Data:** needs the files changed and the commit message (one search, a few minutes).
"bot_comments" is a new count; the bot count already exists per comment and can be added.

**Risks:**

- Many changes need no test: documentation, release notes, configuration, release tags.
  They would all fall in the "no test files" group.
- Bot comments mostly come from CI, which runs once per patch set. More patch sets give
  more bot comments automatically.
- "Explanation of why" cannot be read reliably by a rule. A rule would need wording you
  approve, or the messages need reading by hand.

**Decision H3-a: one hypothesis or several?** It combines two causes (tests, message) and
two outcomes (bot, human).

- a. Keep as one: either condition counts
- b. Split into H3a (test files) and H3b (commit message), each tested on both outcomes

**Decision H3-b: what is a test file?**

- a. A path rule, for example a folder named `test` or `tests`, or a file name starting
  with `test_` or ending in `_test`; you approve the list
- b. Also leave out changes that touch no code at all (only docs, YAML, release notes)

**Decision H3-c: "short commit message lacking rationale"**

- a. Measurable signals only: message length under N words (you choose N), and no linked
  bug or story (lines such as `Closes-Bug:`, `Related-Bug:`, `Story:`, `Task:`)
- b. a, plus reading a random sample by hand to check the rule
- c. Read and label by hand for a random sample only

**Decision H3-d: bot comments.** Count per change, or per patch set, so that changes with
more uploads are not favoured?

### H4 (core files)

> changes touching files in the top decile of change frequency in their project over the
> prior 12 months get more human_comments.

**Data:** needs 12 months of file history for each project. With 435 projects, this means
cloning their Git repositories, which is many gigabytes and hours of work.

**Decision H4-a: scope**

- a. All 435 projects
- b. Only projects with at least 20 changes in November (46 projects, 2,582 changes)
- c. A few large projects that you choose

**Decision H4-b: "prior 12 months"**

- a. 12 months before each change was created
- b. One window for all: November 2025 to October 2026

**Decision H4-c: "touching"**

- a. At least one file in the top decile
- b. The share of the change's files that are in the top decile

### H5 (bot clarity, exploratory)

> for a few case studies, check whether ambiguous bot comments are followed by human
> follow-up questions.

**Data:** available. Bot comments that are review-like: Archon [review agent] (364 inline
comments), teim-ci (294), Zuul (621 inline). Most other bot comments are CI results.

**Decision H5-a: what makes a bot comment "ambiguous"?** You decide this when reading;
the analysis cannot define it for you. Write the definition here before reading cases.

**Decision H5-b: how to pick cases**

- a. Random bot comments that have a human reply in the same thread
- b. Random bot comments, with or without a reply (also shows how often nobody answers)
- c. Chosen by you

**Decision H5-c: how many cases** (for example 10 or 20)

### H6 (newcomers)

> authors with fewer than 3 prior changes in the project get more human_comments.

**Data:** needs each author's earlier changes in the project: 1,504 author–project pairs,
one Gerrit search each (about 40 minutes).

**Decision H6-a: what counts as a prior change**

- a. Merged changes only
- b. Merged or abandoned
- c. Any change uploaded, even if still open

**Decision H6-b: prior to when?** Before this change was created, or before 1 November?

**Decision H6-c: in the project, or anywhere on OpenDev?** The hypothesis says in the
project; someone new to a project may still be experienced elsewhere. Keep as written,
or also test OpenDev-wide?

### H7 (CI failure)

> changes with a failing Verified/Zuul result get a different number of human_comments
> (direction to be determined).

**Data:** available. 1,602 of 4,202 changes got Verified-1 or -2 at some point.

**Risk:** after a failure, people often write "recheck", which is currently counted as a
human comment (see G1). Without a decision there, this hypothesis partly counts its own
cause.

**Decision H7-a: "failing"**

- a. Failed at least once
- b. Failed on the final patch set
- c. Number of failures

**Decision H7-b: which CI.** Zuul only, or also third-party CI systems that vote Verified?

### H8 (latency)

> longer time to first human review is associated with more human_comments, controlling
> for size.

**Data:** available.

**Risks:**

- Changes with no human comment never get a "first human review" (2,221 changes, 53%).
  They cannot be in this test unless a vote also counts as a review.
- A change that is open longer has more time to collect comments, so a link between
  waiting time and comments can come from the time alone.

**Decision H8-a: "first human review"**

- a. First human comment
- b. First human comment or vote (Code-Review +1, -1, +2, -2)

**Decision H8-b: measured from**

- a. Creation of the change
- b. Upload of the first patch set that is not work in progress

**Decision H8-c: "controlling for size"**

- a. Compare within size groups (for example quartiles of lines changed)
- b. A regression model with size as a second variable

## Suggested order of work

1. You answer the decisions above.
2. You label the 200-comment audit, to measure errors in the human count.
3. One download for H1 and H3: files changed and commit message for every change.
4. Tests that need no new download: H2, H7, H8, then H1 and H3.
5. H6, then H4 if its scope is decided.
6. H5 case studies, and cases that contradict any result.
7. Short report.

Not decided in this plan: report format and length (DECISIONS.md, "Still to decide").
