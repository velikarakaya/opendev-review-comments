#!/usr/bin/env python3
"""H4: share of a change's files that are core files of its project.

For each change in the 46 cloned projects (clone_repos.py):
- history: every non-merge commit on the main branch (HEAD of the clone, master or main;
  Q11), including copies that came in through merged branches; renames not followed;
- window: the 12 months before the change was created, by commit time (H4-b);
- frequency: number of commits in the window that touched the file;
- core: the top 10% of the files changed at least once in the window (K1), all files tied
  at the cut-off included;
- files of the change: its first patch set (K2), without Gerrit's own entries.

Writes data/november/core_files.csv (change, files, core_files, core_share, touches_core)
data/november/core_share_per_project.csv (T1: how far each project's core set is from
10%, since tied files are included), and data/november/h4_check_5.csv, 5 random changes with each file's count, to check by
hand against the file history on opendev.org.
"""
import bisect
import csv
import json
import math
import random
import subprocess
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path

from file_rules import NOT_CODE, TEST_FILE, files_of, generated_kind
from comment_rules import BASE

CHANGES = Path("data/november/changes.csv")
RAW_CHANGES = Path("data/raw/november/changes.json")
REPOS = Path("data/raw/repos")
OUT = Path("data/november/core_files.csv")
CHECK = Path("data/november/h4_check_5.csv")
PROJECTS = Path("data/november/core_share_per_project.csv")
SEED = 20261221
YEAR = timedelta(days=365)


def history(project, since):
    """Commits on the main branch since `since`, as (commit time, files), oldest first."""
    log = subprocess.run(
        ["git", "-C", str(REPOS / f"{project}.git"), "log", "HEAD", "--no-merges",
         "--no-renames", f"--since={since.isoformat()}", "--format=%x1e%ct", "--name-only"],
        capture_output=True, text=True, check=True).stdout
    commits = []
    # Each commit starts with a record separator (0x1e), which no file name contains.
    for block in log.split("\x1e")[1:]:
        lines = [line for line in block.splitlines() if line.strip()]
        commits.append((int(lines[0]), lines[1:]))
    return sorted(commits)


def default_branch(project):
    ref = subprocess.run(["git", "-C", str(REPOS / f"{project}.git"), "symbolic-ref", "HEAD"],
                         capture_output=True, text=True, check=True).stdout.strip()
    return ref.removeprefix("refs/heads/")


def core_files(commits, times, created, keep):
    """Return (frequency of each kept file in the window, set of core files)."""
    end = int(created.timestamp())
    start = int((created - YEAR).timestamp())
    frequency = Counter()
    for _, files in commits[bisect.bisect_left(times, start):bisect.bisect_left(times, end)]:
        frequency.update(f for f in files if keep(f))
    if not frequency:
        return frequency, set()
    counts = sorted(frequency.values(), reverse=True)
    cut = counts[math.ceil(len(counts) / 10) - 1]  # top 10%; ties at the cut included
    return frequency, {f for f, n in frequency.items() if n >= cut}


def is_code(path):
    """K3 primary: not a test, documentation, YAML, release note or generated file."""
    return not (TEST_FILE.search(path) or NOT_CODE.search(path) or generated_kind(path))


def any_file(path):
    return True


def measures(files, frequency, core, suffix):
    touched = [f for f in files if f in core]
    return {
        f"files{suffix}": len(files),
        f"core_files{suffix}": len(touched),
        f"core_share{suffix}": round(len(touched) / len(files), 4) if files else "",
        f"touches_core{suffix}": bool(touched) if files else "",
        f"core_cutoff{suffix}": min((frequency[f] for f in core), default=""),
        # T1: ties at the cut-off are core, so the core set can exceed 10% of the files.
        f"window_files{suffix}": len(frequency),
        f"window_core{suffix}": len(core),
    }


def window_commits(project, branch, path, created):
    """Commits in the window that touched one file, by a separate git query (check page)."""
    return subprocess.run(
        ["git", "-C", str(REPOS / f"{project}.git"), "log", branch, "--no-merges",
         "--full-history", "--no-renames", f"--since={(created - YEAR).isoformat()}",
         f"--until={created.isoformat()}", "--format=%h %cd", "--date=format:%Y-%m-%d",
         "--", path], capture_output=True, text=True, check=True).stdout.split("\n")[:-1]


def main():
    created = {str(c["_number"]): datetime.strptime(c["created"][:19], "%Y-%m-%d %H:%M:%S")
               .replace(tzinfo=timezone.utc) for c in json.loads(RAW_CHANGES.read_text())}
    with CHANGES.open(newline="", encoding="utf-8") as handle:
        changes = [r for r in csv.DictReader(handle)
                   if (REPOS / f"{r['project']}.git").exists()]
    by_project = defaultdict(list)
    for r in changes:
        by_project[r["project"]].append(r)

    rows, details = [], {}
    for project, members in sorted(by_project.items()):
        commits = history(project, min(created[r["change"]] for r in members) - YEAR)
        times = [t for t, _ in commits]
        for r in members:
            when = created[r["change"]]
            files = sorted(files_of(int(r["change"]), 0))
            code_frequency, code_core = core_files(commits, times, when, is_code)
            all_frequency, all_core = core_files(commits, times, when, any_file)
            rows.append({"change": r["change"], "project": project,
                         # Primary (K3): code files only. Sensitivity: any file.
                         **measures([f for f in files if is_code(f)], code_frequency,
                                    code_core, ""),
                         **measures(files, all_frequency, all_core, "_any")})
            details[r["change"]] = (project, [
                (f, all_frequency.get(f, 0), is_code(f), f in code_core, f in all_core)
                for f in files])
    rows.sort(key=lambda r: int(r["change"]))
    with OUT.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

    primary = sorted(r["change"] for r in changes if not r["excluded"])
    check = []
    for number in random.Random(SEED).sample(primary, 5):
        project, files = details[number]
        branch = default_branch(project)
        when = created[number]
        row = next(r for r in rows if r["change"] == number)
        lines = [f"Window: {when - YEAR:%Y-%m-%d} to {when:%Y-%m-%d %H:%M} UTC "
                 f"(the 12 months before the change was created).",
                 f"Core code file: changed in at least {row['core_cutoff']} commits. "
                 f"Core (any file): at least {row['core_cutoff_any']}.",
                 "Commits are counted on the full history of the main branch. The opendev.org",
                 "history page can show fewer when the same patch came in twice through a merged",
                 "branch; then check that each listed commit ID changes the file.", ""]
        for path, count, code, core_code, core_any in files:
            listed = window_commits(project, branch, path, when)
            flag = ("CORE CODE" if core_code else "core (any file)" if core_any
                    else "not core") + ("" if code else ", not a code file")
            lines.append(f"{path}\n  {count} commits in the window: {flag}"
                         + ("" if len(listed) == count else "  !! MISMATCH WITH LIST BELOW"))
            lines += [f"    {line}" for line in listed]
            lines.append(f"  history: https://opendev.org/{project}/commits/branch/{branch}/{path}")
            lines.append("")
        check.append({"change": number, "url": f"{BASE}/c/{project}/+/{number}",
                      "project": project, "branch": branch,
                      "core_share": row["core_share"], "core_share_any": row["core_share_any"],
                      "details": "\n".join(lines)})
    with CHECK.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(check[0]))
        writer.writeheader()
        writer.writerows(check)
    print(f"{len(rows)} changes in {len(by_project)} projects: {OUT}; check sample: {CHECK}")
    write_project_report(rows)


def write_project_report(rows):
    """T1: per project, the median share of window files that are core (target 10%)."""
    by_project = defaultdict(list)
    for r in rows:
        by_project[r["project"]].append(r)
    out = []
    for project, members in sorted(by_project.items()):
        line = {"project": project, "changes": len(members)}
        for suffix in ("", "_any"):
            shares = sorted(r[f"window_core{suffix}"] / r[f"window_files{suffix}"]
                            for r in members if r[f"window_files{suffix}"])
            line[f"core_percent_median{suffix}"] = (
                round(100 * shares[len(shares) // 2], 1) if shares else "")
        out.append(line)
    with PROJECTS.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(out[0]))
        writer.writeheader()
        writer.writerows(out)
    print(f"Core share per project: {PROJECTS}")

if __name__ == "__main__":
    main()
