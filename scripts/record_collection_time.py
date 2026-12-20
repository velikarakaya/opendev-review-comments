"""Record when the raw data was downloaded from Gerrit.

The download logs have no timestamps, so the times are the modification times of the saved
files in data/raw/november/ (each file is written once, when its answer arrives). Writes the
first and last time per part, in UTC, to data/november/collection.json.
"""
import json
from datetime import datetime, timezone
from pathlib import Path

RAW = Path("data/raw/november")
PARTS = {
    "change list": [RAW / "changes.json"],
    "comments": sorted((RAW / "comments").iterdir()),
    "messages": [RAW / "messages.json"],
    "revisions": sorted((RAW / "revisions").iterdir()),
    "file histories": sorted((RAW / "history").iterdir()),
}


def utc(seconds):
    return datetime.fromtimestamp(seconds, timezone.utc).strftime("%Y-%m-%d %H:%M UTC")


def main():
    record = {"source": "https://review.opendev.org (Gerrit REST API)",
              "how": "modification times of the saved files in data/raw/november/",
              "parts": {}}
    for name, files in PARTS.items():
        times = [f.stat().st_mtime for f in files]
        record["parts"][name] = {"files": len(files), "first": utc(min(times)), "last": utc(max(times))}
        print(f"{name:15} {len(files):5} files  {utc(min(times))} -> {utc(max(times))}")
    out = Path("data/november/collection.json")
    out.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
    print(f"Saved {out}")


if __name__ == "__main__":
    main()
