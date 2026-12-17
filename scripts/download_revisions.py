#!/usr/bin/env python3
"""Download every patch set of the November changes: files changed and commit message.

Saves one file per change to data/raw/november/revisions/<number>.json, holding for
each patch set its number, upload time, uploader, commit message and changed files with
their line counts. Uses the saved list of changes, so the set of changes stays fixed.
Run it again after an interruption: changes already saved are skipped.
"""
import json
import urllib.parse
from pathlib import Path

from download_all import RAW, load, save
from download_sample import get_json

OUT = RAW / "revisions"
BATCH = 20  # changes per request
OPTIONS = ["ALL_REVISIONS", "ALL_FILES", "ALL_COMMITS"]
FILE_FIELDS = ("status", "old_path", "binary", "lines_inserted", "lines_deleted")


def keep(change):
    """Keep what the analysis needs, and drop hashes, sizes and email addresses."""
    revisions = []
    for revision in change["revisions"].values():
        revisions.append({
            "number": revision["_number"],
            "created": revision["created"],
            "uploader": revision["uploader"]["_account_id"],
            "kind": revision.get("kind"),
            "message": revision["commit"]["message"],
            "files": {path: {k: info[k] for k in FILE_FIELDS if k in info}
                      for path, info in revision.get("files", {}).items()},
        })
    return sorted(revisions, key=lambda r: r["number"])


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    numbers = [c["_number"] for c in load(RAW / "changes.json")]
    missing = [n for n in numbers if not (OUT / f"{n}.json").exists()]
    print(f"{len(numbers) - len(missing)} already saved, {len(missing)} to download", flush=True)
    for start in range(0, len(missing), BATCH):
        batch = missing[start:start + BATCH]
        query = " OR ".join(f"change:{n}" for n in batch)
        params = [("q", query), ("n", len(batch))] + [("o", o) for o in OPTIONS]
        found = {c["_number"]: c for c in get_json("/changes/?" + urllib.parse.urlencode(params))}
        for number in batch:
            if number in found:
                save(OUT / f"{number}.json", keep(found[number]))
            else:
                print(f"{number} not returned", flush=True)
        print(f"{min(start + BATCH, len(missing))}/{len(missing)}", flush=True)


if __name__ == "__main__":
    main()
