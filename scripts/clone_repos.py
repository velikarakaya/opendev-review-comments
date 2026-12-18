#!/usr/bin/env python3
"""Clone the projects with at least 20 changes in November 2026, for H4 (core files).

Blobless bare clones: commits, trees and file names, but no file contents, which H4 does
not need. Saved in data/raw/repos/<project>.git (not in Git). A clone is made in a
temporary folder and renamed when complete, so run again to continue after a stop.
"""
import csv
import shutil
import subprocess
import sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

CHANGES = Path("data/november/changes.csv")
REPOS = Path("data/raw/repos")
MIN_CHANGES = 20  # H4 scope: projects with at least 20 changes in November (46 projects)
AT_ONCE = 3


def projects():
    with CHANGES.open(newline="", encoding="utf-8") as handle:
        counts = Counter(r["project"] for r in csv.DictReader(handle))
    return sorted(p for p, n in counts.items() if n >= MIN_CHANGES)


def clone(project):
    target = REPOS / f"{project}.git"
    if target.exists():
        return project, "already there"
    partial = REPOS / f"{project}.partial"
    shutil.rmtree(partial, ignore_errors=True)
    partial.parent.mkdir(parents=True, exist_ok=True)
    result = subprocess.run(
        ["git", "clone", "--quiet", "--bare", "--filter=blob:none",
         f"https://opendev.org/{project}", str(partial)],
        capture_output=True, text=True)
    if result.returncode != 0:
        shutil.rmtree(partial, ignore_errors=True)
        return project, "failed: " + result.stderr.strip()[-200:]
    partial.rename(target)
    return project, "cloned"


def main():
    wanted = projects()
    print(f"{len(wanted)} projects", flush=True)
    failed = []
    with ThreadPoolExecutor(AT_ONCE) as pool:
        for project, status in pool.map(clone, wanted):
            print(f"{project}: {status}", flush=True)
            if status.startswith("failed"):
                failed.append(project)
    if failed:
        sys.exit(f"Not cloned: {failed}. Run again to retry.")


if __name__ == "__main__":
    main()
