#!/usr/bin/env python3
"""Download every comment and message on the OpenDev changes closed in November 2026.

Saves to data/raw/november/:
  changes.json            every change closed in the window
  comments/<number>.json  the comments of one change, without email fields
  messages.json           the messages of every change: votes, events, CI results and text

Then writes data/november/changes.csv and data/november/comments.csv.
Run it again after an interruption: files already saved are not downloaded again.
"""
import http.client
import json
import sys
from pathlib import Path

from download_sample import (
    END, START, closed_at, find_closed_changes, get_json, search, without_emails)
from label_sample import write_tables

RAW = Path("data/raw/november")
OUT = Path("data/november")
MAX_FAILURES_IN_A_ROW = 5


def save(path, data):
    # Write then rename, so an interrupted run leaves no partial file.
    partial = path.with_suffix(".tmp")
    partial.write_text(json.dumps(without_emails(data), indent=1), encoding="utf-8")
    partial.rename(path)


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def download():
    (RAW / "comments").mkdir(parents=True, exist_ok=True)
    list_file = RAW / "changes.json"
    if not list_file.exists():
        closed = find_closed_changes()
        save(list_file, [closed[number] for number in sorted(closed)])
    changes = load(list_file)

    # Gerrit reports the number of comments, so changes without any need no request.
    wanted = [c["_number"] for c in changes if c["total_comment_count"]]
    print(f"{len(changes)} changes closed, {len(wanted)} have comments", flush=True)
    saved = sum((RAW / "comments" / f"{number}.json").exists() for number in wanted)
    print(f"{saved} already saved, {len(wanted) - saved} to download", flush=True)
    failed, in_a_row = [], 0
    for done, number in enumerate(wanted, 1):
        path = RAW / "comments" / f"{number}.json"
        if not path.exists():
            try:
                save(path, get_json(f"/changes/{number}/comments"))
                in_a_row = 0
            except (OSError, http.client.HTTPException) as error:
                failed.append(number)
                in_a_row += 1
                print(f"{number} failed: {error}", file=sys.stderr, flush=True)
                if in_a_row == MAX_FAILURES_IN_A_ROW:
                    sys.exit("Connection problem. Saved files are kept; run the script again.")
        if done % 100 == 0:
            print(f"{done}/{len(wanted)}", flush=True)
    return changes, failed


def download_messages(changes):
    """Save the change messages, which hold votes, events and text outside /comments."""
    path = RAW / "messages.json"
    if not path.exists():
        options = ["MESSAGES", "DETAILED_ACCOUNTS"]
        merged = f'status:merged mergedafter:"{START} +0000" mergedbefore:"{END} +0000"'
        abandoned = f'status:abandoned after:"{START} +0000"'
        found = {c["_number"]: c["messages"]
                 for c in search(merged, options) + search(abandoned, options)}
        messages = {}
        for change in changes:
            number = change["_number"]
            if number not in found:  # reopened since the list was saved
                found[number] = get_json(f"/changes/{number}/detail")["messages"]
            messages[number] = found[number]
        save(path, messages)
    return load(path)


def read_records(changes, messages):
    for change in changes:
        number = change["_number"]
        path = RAW / "comments" / f"{number}.json"
        yield {
            "change": {**change, "messages": messages[str(number)]},
            "closed_at": closed_at(change),
            "inline_comments": load(path) if path.exists() else {},
        }


def main():
    changes, failed = download()
    if failed:
        sys.exit(f"Not downloaded: {failed}. Run the script again.")
    messages = download_messages(changes)
    write_tables(read_records(changes, messages), OUT)


if __name__ == "__main__":
    main()
