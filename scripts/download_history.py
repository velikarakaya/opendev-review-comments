#!/usr/bin/env python3
"""Count each change author's earlier closed changes, for H6 (newcomers).

For every change, asks Gerrit how many merged and abandoned changes the same owner had
closed before this change was created: in the same project (primary) and anywhere on
OpenDev (secondary). Counts stop at 3, since H6 only asks "fewer than 3".

- merged: `mergedbefore:` uses the merge time, so it is exact.
- abandoned: `before:` uses the last update. A change counted this way was surely closed
  before; one abandoned before but updated afterwards is missed (a slight undercount).

Saves data/raw/november/history/<change>.json. Run again to continue after a stop.
"""
import json
import sys
import urllib.parse
from pathlib import Path

from download_all import RAW, load, save
from download_sample import get_json

CAP = 3
PER_REQUEST = 2  # Gerrit allows 10 queries per request; each change needs 4
OUT = RAW / "history"
MAX_FAILURES_IN_A_ROW = 5


def queries(change):
    owner = change["owner"]["_account_id"]
    created = f'"{change["created"][:19]} +0000"'
    project = f'project:"{change["project"]}"'
    return {
        "project_merged": f"owner:{owner} {project} status:merged mergedbefore:{created}",
        "project_abandoned": f"owner:{owner} {project} status:abandoned before:{created}",
        "all_merged": f"owner:{owner} status:merged mergedbefore:{created}",
        "all_abandoned": f"owner:{owner} status:abandoned before:{created}",
    }


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    todo = [c for c in load(RAW / "changes.json")
            if not (OUT / f"{c['_number']}.json").exists()]
    print(f"{len(todo)} changes to ask about", flush=True)
    failures = 0
    for start in range(0, len(todo), PER_REQUEST):
        batch = todo[start:start + PER_REQUEST]
        asked = [(c, name, q) for c in batch for name, q in queries(c).items()]
        params = [("q", q) for _, _, q in asked] + [("n", CAP)]
        try:
            answers = get_json("/changes/?" + urllib.parse.urlencode(params))
            failures = 0
        except Exception as error:  # noqa: BLE001 - logged, and stopped after several
            failures += 1
            print(f"failed at {batch[0]['_number']}: {error}", flush=True)
            if failures >= MAX_FAILURES_IN_A_ROW:
                sys.exit("Too many failures in a row. Run again later to continue.")
            continue
        counts = {}
        for (change, name, _), found in zip(asked, answers):
            counts.setdefault(change["_number"], {})[name] = len(found)
        for number, result in counts.items():
            save(OUT / f"{number}.json", result)
        done = start + len(batch)
        if done % 250 < PER_REQUEST:
            print(f"{done} of {len(todo)}", flush=True)
    missing = sum(not (OUT / f"{c['_number']}.json").exists() for c in load(RAW / "changes.json"))
    print("Missing:", missing)


if __name__ == "__main__":
    main()
