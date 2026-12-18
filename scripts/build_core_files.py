#!/usr/bin/env python3
"""H4: share of a change's files that are core files of its project.

For each change in the 46 cloned projects (clone_repos.py):
- history: commits on the main branch (HEAD of the clone, master or main; Q11), merge
  commits left out, renames not followed (a renamed file starts with no history);
- window: the 12 months before the change was created, by commit time (H4-b);
- frequency: number of commits in the window that touched the file;
- core: the top 10% of the files changed at least once in the window (K1), all files tied
  at the cut-off included;
- files of the change: its first patch set (K2), without Gerrit's own entries.

Writes data/november/core_files.csv (change, files, core_files, core_share, touches_core)
and data/november/h4_check_5.csv, 5 random changes with each file's count, to check by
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

from file_rules import files_of
from label_sample import BASE

CHANGES = Path("data/november/changes.csv")
RAW_CHANGES = Path("data/raw/november/changes.json")
REPOS = Path("data/raw/repos")
OUT = Path("data/november/core_files.csv")
CHECK = Path("data/november/h4_check_5.csv")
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


def core_files(commits, times, created):
    """Return (frequency of each file in the window, set of core files)."""
    end = int(created.timestamp())
    start = int((created - YEAR).timestamp())
    frequency = Counter()
    for _, files in commits[bisect.bisect_left(times, start):bisect.bisect_left(times, end)]:
        frequency.update(files)
    if not frequency:
        return frequency, set()
    counts = sorted(frequency.values(), reverse=True)
    cut = counts[math.ceil(len(counts) / 10) - 1]  # top 10%; ties at the cut included
    return frequency, {f for f, n in frequency.items() if n >= cut}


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
            frequency, core = core_files(commits, times, created[r["change"]])
            files = sorted(files_of(int(r["change"]), 0))
            touched = [f for f in files if f in core]
            rows.append({
                "change": r["change"],
                "project": project,
                "files": len(files),
                "core_files": len(touched),
                "core_share": round(len(touched) / len(files), 4) if files else "",
                "touches_core": bool(touched),
                "window_files": len(frequency),
                "core_cutoff": min((frequency[f] for f in core), default=""),
            })
            details[r["change"]] = (project, [(f, frequency.get(f, 0), f in core)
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
        row = next(r for r in rows if r["change"] == number)
        lines = [f"Window: 12 months before {created[number]:%Y-%m-%d %H:%M} UTC. "
                 f"{row['window_files']} files changed in it; core = changed in at least "
                 f"{row['core_cutoff']} commits.", ""]
        for path, count, is_core in files:
            lines.append(f"{'CORE ' if is_core else '     '}{count:4} commits  {path}")
            lines.append(f"      https://opendev.org/{project}/commits/branch/"
                         f"{default_branch(project)}/{path}")
        check.append({"change": number, "url": f"{BASE}/c/{project}/+/{number}",
                      "project": project, "branch": default_branch(project),
                      "core_share": row["core_share"],
                      "details": "\n".join(lines)})
    with CHECK.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(check[0]))
        writer.writeheader()
        writer.writerows(check)
    print(f"{len(rows)} changes in {len(by_project)} projects: {OUT}; check sample: {CHECK}")


if __name__ == "__main__":
    main()
