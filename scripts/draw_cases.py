#!/usr/bin/env python3
"""Choose the case studies on purpose, by a written rule, so no case is picked by hand.

Rule (decided by Veli, 2026-12-20): for each hypothesis, among the reports in the situation
it describes,
  fits:          a report with several (2 or more) reviewer comments, the most typical one:
                 its comment count is closest to the median of that group; ties go to the
                 report whose lines changed are closest to the group's median, then to the
                 lowest report number;
  goes against:  a report in the same situation with 0 reviewer comments, the one closest
                 in lines changed to the "fits" report (then the lowest report number), so
                 the two differ in comments but not much in size.
For H5, "fits" means a person replied to a review bot's line comment, "goes against" that
nobody did. Nothing is random here. The rule runs on comments by people (CHOSEN_ON below).

Writes, for the hand-check page (scripts/label_server.py):
  data/november/cases.csv    16 reports, 2 per hypothesis
  data/november/h5_bot_comments.csv   20 bot review comments for H5 (7 Archon, 7 teim-ci,
                             6 Zuul), a random sample (seed below), each with the replies by
                             people in its thread
Run from the repository root: .venv/bin/python scripts/draw_cases.py
"""
import gzip
import json
import random

import pandas as pd

from analyse import CURRENT_HYPOTHESES, COUNT, DATA, OUT, hypotheses, load, several_cutoffs

SEED = 20261223  # for the H5 bot comment sample only

# Two reports per hypothesis: one that fits it (the situation it describes, with several
# comments) and one that goes against it (the same situation, no comments).
# (case id, hypothesis, situation in words, situation as a query, which reports).
# {large}, {small} and {long} are the top quarter of lines, the lowest quarter of lines and
# the top quarter of waiting time.
SITUATIONS = [
    ("H1", "Large report (lines in the top quarter)", "lines_first >= {large}", "primary"),
    ("H2", "Very small report (lines in the lowest quarter)", "lines_first > 0 and lines_first <= {small}", "primary"),
    ("H3", "No test file in a code change, or a short commit message without a bug link",
     "(~no_code_first and ~has_test_first) or short_no_rationale", "primary"),
    ("H4", "All of the report's code files are core files", "core_share == 1", "primary"),
    ("H5", "Review bots (Archon, teim-ci, Zuul) commented on lines; fits: a person replied to one",
     "bot_line_comments > 0", "all"),
    ("H6", "Author has fewer than 3 earlier changes in the project", "newcomer_project", "primary"),
    ("H7", "Zuul CI failed at least once", "zuul_failed_any", "primary"),
    ("H8", "Waited longest for the first human review (top quarter)", "hours_to_first_review >= {long}", "primary"),
]
SEVERAL = 2  # "several" = more than once (Veli's words); the top quarter of reports
# Veli, 2026-12-20: "case studies cover the pre-registered confirmatory hypotheses". The other
# cases stay in cases.csv with in_report = False. H3 cases are H3a cases (code, no test file).
IN_REPORT = {"H1", "H3", "H4", "H6", "H7"}
# The cases were chosen and labelled on the count of comments by people. When AI code reviewers
# were added to the count (2026-12-20), Veli kept the same cases ("Keep my 10 cases"), so the
# rule still runs on that count; the pages show the current count.
CHOSEN_ON = "comments_people"
H5_ACCOUNTS = [("Archon [review agent]", 7), ("teim-ci", 7), ("Zuul", 6)]


def distribution_label(n, cutoffs):
    """Map a reviewer comment count to the 5 clean distribution labels."""
    q25 = cutoffs["top quarter"]
    q90 = cutoffs["top tenth"]
    q95 = cutoffs["top 5%"]
    if n == 0:
        return "0 (no reviewer comments)"
    if n < q25:
        return "1 (above median)"
    if n < q90:
        return f"{q25}–{q90 - 1} (top quarter)"
    if n < q95:
        return f"{q90}–{q95 - 1} (top tenth)"
    return f"{q95}+ (top 5%)"


def details(r, dist_label):
    """The facts of one report, as plain lines for the page."""
    yes = lambda v: "yes" if v else "no"
    if pd.isna(r.core_share):
        core = "not measured (project not among the 46 with 20+ reports, or no code files)"
    else:
        core = f"{r.core_share:.0%} of its {int(r.files)} code files"
    return "\n".join([
        f"{r.subject}",
        "",
        f"Review comments: {int(r[COUNT])}  [{dist_label}]  ({int(r.comments_people)} by people, "
        f"{int(r.ai_review)} by AI code reviewers)",
        f"Not counted: {int(r.ci_commands)} CI commands (\"recheck\", \"run-...\"), "
        f"{int(r.ci_status)} CI results, {int(r.comments_bots_author - r[COUNT])} linter/author comments",
        f"Status: {r.status}, open {r.days_open:.0f} days",
        f"Size: {r.lines_first} lines changed ({r.added_first} added, {r.deleted_first} deleted) in "
        f"{r.files_first} files, on patch set 1 of {r.patch_sets}",
        "  (one report is one commit; each new version of it is a patch set. Size is measured on",
        "   patch set 1, the version reviewers saw first, without translation, lock, generated",
        "   and vendored files.)",
        f"Test file in patch set 1: {yes(r.has_test_first)}",
        f"Author is a newcomer to the project: {yes(r.newcomer_project)}",
        f"Zuul CI failed at least once: {yes(r.zuul_failed_any)}",
        f"Core files: {core}",
        f"Short commit message without a bug link: {yes(r.short_no_rationale)}",
        "Hours from ready for review to the first human review: "
        + (f"{r.hours_to_first_review:.1f}" if pd.notna(r.hours_to_first_review)
           else "not measured: never marked ready for review (left out of H8)" if pd.notna(r.first_human_review_at)
           else "never reviewed by a person"),
        f"Review-bot line comments (Archon, teim-ci, Zuul): {r.bot_line_comments}, "
        f"with a reply by a person: {r.bot_line_replies}",
    ])


def fmt_p(p):
    return f"{p:.1e}" if p < 0.001 else f"{p:.3f}"


def hypothesis_results():
    """Build a concise dataset-wide empirical result string per hypothesis from results/."""
    tests = pd.read_csv(OUT / "tests.csv").query("group == 'primary'").set_index("test")
    h2 = pd.read_csv(OUT / "h2.csv").query("group == 'primary'").set_index("measure")
    models = pd.read_csv(OUT / "models.csv").query("group == 'primary'")

    def m_est(model_name, part, term):
        row = models[(models.model == model_name) & (models.part == part) & (models.term == term)].iloc[0]
        return row.estimate, row.p

    l_rr, l_p = m_est("main", "how many (truncated NB)", "log_lines")
    f_or, f_p = m_est("main", "any comment (logit)", "log_files")
    f_rr, f_rp = m_est("main", "how many (truncated NB)", "log_files")
    t_rr, t_p = m_est("main", "how many (truncated NB)", "has_test_first")
    n_or, n_p = m_est("main", "any comment (logit)", "newcomer_project")
    n_rr, n_rp = m_est("main", "how many (truncated NB)", "newcomer_project")
    z_or, z_p = m_est("main", "any comment (logit)", "zuul_failed_any")
    z_rr, z_rp = m_est("main", "how many (truncated NB)", "zuul_failed_any")
    c_or, c_p = m_est("H4", "any comment (logit)", "core_share")
    c_rr, c_rp = m_est("H4", "how many (truncated NB)", "core_share")
    w_or, w_p = m_est("H8", "any comment (logit)", "log_hours")
    w_rr, w_rp = m_est("H8", "how many (truncated NB)", "log_hours")

    h1l, h1f = tests.loc["H1 lines"], tests.loc["H1 files"]
    h3a, h3b = tests.loc["H3a no test file"], tests.loc["H3b short message"]
    h4, h6, h7, h8 = tests.loc["H4 core files"], tests.loc["H6 newcomer"], tests.loc["H7 CI failure"], tests.loc["H8 wait for review"]
    h2d, h2c = h2.loc["comments per changed line"], h2.loc["comments"]

    return {
        "H1": (f"SUPPORTED (lines): Spearman rho = {h1l.rho:+.3f} (p_Holm = {fmt_p(h1l.p_holm)}), "
               f"files rho = {h1f.rho:+.3f} (p_Holm = {fmt_p(h1f.p_holm)}). "
               f"Hurdle model: log_lines RR = {l_rr:.2f} (p = {fmt_p(l_p)}); "
               f"controlling for lines, log_files OR = {f_or:.2f} (p = {fmt_p(f_p)}), RR = {f_rr:.2f} (p = {fmt_p(f_rp)})."),
        "H2": (f"SUPPORTED (exploratory density): very small ({h2d.very_small_lines} lines) average "
               f"{h2d.mean_small:.2f} comments/line vs {h2d.mean_medium:.2f} for medium ({h2d.medium_lines} lines) "
               f"(rank-biserial r = {h2d.rank_biserial:+.3f}, p = {fmt_p(h2d.p)}); "
               f"in raw counts, small get fewer ({h2c.mean_small:.2f} vs {h2c.mean_medium:.2f})."),
        "H3": (f"OPPOSITE (not supported): H3a no-test Spearman rho = {h3a.rho:+.3f} (p_Holm = {fmt_p(h3a.p_holm)}; "
               f"mean {h3a.mean_yes:.2f} without test vs {h3a.mean_no:.2f} with test). Side note (exploratory): in the "
               f"hurdle model holding size fixed, has_test_first RR = {t_rr:.2f} in the count part only (p = {fmt_p(t_p)}, not corrected). "
               f"H3b short message (exploratory): rho = {h3b.rho:+.3f} (p = {fmt_p(h3b.p)}; mean {h3b.mean_yes:.2f} vs {h3b.mean_no:.2f})."),
        "H4": (f"{'OPPOSITE (not supported)' if h4.p_holm < 0.05 and h4.rho < 0 else 'NO CLEAR DIFFERENCE'}: Spearman rho = {h4.rho:+.3f} (p_Holm = {fmt_p(h4.p_holm)}, n = {int(h4.changes):,}). "
               f"Hurdle model: core_share OR = {c_or:.2f} (p = {fmt_p(c_p)}), RR = {c_rr:.2f} (p = {fmt_p(c_rp)})."),
        "H5": ("EXPLORATORY (qualitative case study): evaluated by hand via Tabs 6 & 7 "
               "(20 sampled Archon / teim-ci / Zuul line comments) and this fits/against pair."),
        "H6": (f"SUPPORTED: Spearman rho = {h6.rho:+.3f} (p_Holm = {fmt_p(h6.p_holm)}; "
               f"mean {h6.mean_yes:.2f} for newcomers vs {h6.mean_no:.2f} for other authors). "
               f"Hurdle model: OR = {n_or:.2f} (p = {fmt_p(n_p)}), RR = {n_rr:.2f} (p = {fmt_p(n_rp)})."),
        "H7": (f"SUPPORTED: Spearman rho = {h7.rho:+.3f} (p_Holm = {fmt_p(h7.p_holm)}; "
               f"mean {h7.mean_yes:.2f} when Zuul failed vs {h7.mean_no:.2f} when not, excluding recheck). "
               f"Hurdle model: OR = {z_or:.2f} (p = {fmt_p(z_p)}), RR = {z_rr:.2f} (p = {fmt_p(z_rp)})."),
        "H8": (f"SUPPORTED for getting any comment (exploratory): Spearman rho = {h8.rho:+.3f} (p = {fmt_p(h8.p)}, n = {int(h8.changes):,}). "
               f"Hurdle model controlling for size: log_hours OR = {w_or:.2f} (p = {fmt_p(w_p)}), "
               f"count RR = {w_rr:.2f} (p = {fmt_p(w_rp)}, ns)."),
    }


def most_typical(pool, by, target, size_target):
    """The report closest to target in column `by`, then closest in lines to size_target,
    then the lowest report number."""
    order = pool.assign(_a=(pool[by] - target).abs(), _b=(pool.lines_first - size_target).abs())
    return order.sort_values(["_a", "_b", "change"]).iloc[0]


def choose_cases(d):
    cutoffs = dict(several_cutoffs(d[COUNT]))
    values = {"large": d.lines_first.quantile(0.75),
              "small": d[d.lines_first > 0].lines_first.quantile(0.25),
              "long": d.hours_to_first_review.quantile(0.75)}
    results_text = hypothesis_results()
    rows = []
    for hyp, situation, query, _ in SITUATIONS:
        group = d.query(query.format(**values))
        if hyp == "H5":
            fits_pool, against_pool = group[group.bot_line_replies > 0], group[group.bot_line_replies == 0]
            words = ("a person replied to a bot line comment", "no person replied")
        else:
            fits_pool, against_pool = group[group[CHOSEN_ON] >= SEVERAL], group[group[CHOSEN_ON] == 0]
            words = (f"{SEVERAL} or more reviewer comments, the most typical", "0 reviewer comments, closest in size")
        fits = most_typical(fits_pool, CHOSEN_ON, fits_pool[CHOSEN_ON].median(), fits_pool.lines_first.median())
        against = most_typical(against_pool, "lines_first", fits.lines_first, fits.lines_first)
        for role, r, pool, word in (("fits", fits, fits_pool, words[0]), ("goes against", against, against_pool, words[1])):
            case = f"{hyp}-{'fits' if role == 'fits' else 'against'}"
            label = distribution_label(int(r[COUNT]), cutoffs)
            rows.append({"case": case, "case_id": f"{case} {int(r.change)}", "hypothesis": hyp,
                         "in_report": hyp in IN_REPORT,
                         "hypothesis_text": CURRENT_HYPOTHESES[hyp], "hypothesis_result": results_text[hyp],
                         "role": role, "rule": f"{situation.split(';')[0]}; {word}",
                         "chosen_from": f"{len(pool):,} reports", "change": int(r.change), "project": r.project,
                         "url": r.url, "subject": r.subject, "comments": int(r[COUNT]),
                         "distribution_label": label, "details": details(r, label)})
    return pd.DataFrame(rows), values


def bot_line_flags(discussions):
    """Per report: line comments by the H5 review bots, and how many got a reply by a person."""
    accounts = {a for a, _ in H5_ACCOUNTS}
    rows = []
    for c in discussions:
        bots = [x for x in c["comments"] if x["author"] in accounts and x["kind"] != "message"]
        replied = sum(any(not y["is_bot"] for y in thread_replies(x["id"], c["comments"])) for x in bots)
        rows.append({"change": c["change"], "bot_line_comments": len(bots), "bot_line_replies": replied})
    return pd.DataFrame(rows)


def thread_replies(comment_id, comments):
    """Every comment in the thread below this one, oldest first."""
    below, frontier = [], {comment_id}
    while frontier:
        found = [c for c in comments if c.get("in_reply_to") in frontier]
        below += found
        frontier = {c["id"] for c in found}
    return sorted(below, key=lambda c: c["date"])


def draw_h5(discussions, rng):
    """From all 4,202 reports: the H5 plan does not limit it to the primary reports, and
    Archon's line comments are almost all on the AI agent's reports (359 of 364)."""
    by_change = {c["change"]: c["comments"] for c in discussions}
    rows = []
    for account, n in H5_ACCOUNTS:
        pool = sorted((c for cs in by_change.values() for c in cs
                       if c["author"] == account and c["kind"] != "message"), key=lambda c: c["id"])
        for c in rng.sample(pool, n):
            replies = thread_replies(c["id"], by_change[c["change"]])
            people = [x for x in replies if not x["is_bot"]]
            reply_text = "\n\n".join(f"{x['author']} ({'author of the report' if x['by_author'] else 'reviewer'}):"
                                     f"\n{x['text']}" for x in people) or "(no reply from a person)"
            where = f"{c['file']}, line {c['line']}" if c.get("line") else c["file"]
            rows.append({"comment": c["id"], "account": account, "change": c["change"],
                         "report_left_out": next(x for x in discussions if x["change"] == c["change"])["excluded"] or "",
                         "where": where, "url": c["url"], "bot_comment": c["text"],
                         "human_replies": reply_text, "replies_by_people": len(people)})
    return pd.DataFrame(rows)


def main():
    discussions = json.load(gzip.open(DATA / "discussions.json.gz", "rt", encoding="utf-8"))
    changes = pd.read_csv(DATA / "changes.csv", usecols=["change", "url", "subject", "status"])
    everything = (load().drop(columns=["status"]).merge(changes, on="change")
                  .merge(bot_line_flags(discussions), on="change"))
    cases, values = choose_cases(everything)  # all 4,202 reports (D03), reviewer comments (D06)
    cases.to_csv(DATA / "cases.csv", index=False)
    h5 = draw_h5(discussions, random.Random(SEED))  # its own draw, independent of the cases
    h5.to_csv(DATA / "h5_bot_comments.csv", index=False)
    print({k: round(v, 1) for k, v in values.items()})
    print(cases[["case", "change", "comments", "distribution_label", "chosen_from"]].to_string(index=False))


if __name__ == "__main__":
    main()
