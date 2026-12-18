#!/usr/bin/env python3
"""Write the discussion of every change as one compressed JSON file.

Output: data/november/discussions.json.gz, a list with one entry per change (report):
its counts (the columns of changes.csv) and every comment and message, oldest first,
with the labels used for counting. Bot messages (CI results) are included. Emails are
removed from names and text.

Read it with:  json.load(gzip.open("data/november/discussions.json.gz", "rt"))
"""
import gzip
import json

from download_all import OUT, RAW, load, read_records
from comment_rules import comment_rows, summarise


def main():
    changes = []
    for record in read_records(load(RAW / "changes.json"), load(RAW / "messages.json")):
        items = {c["id"]: c for cs in record["inline_comments"].values() for c in cs}
        items.update({m["id"]: m for m in record["change"]["messages"]})
        rows = comment_rows(record)
        for row in rows:
            item = items[row["id"]]
            # Where the comment sits and which thread it answers, for reading it in context.
            row["patch_set"] = item.get("patch_set", item.get("_revision_number"))
            row["line"] = item.get("line")
            row["in_reply_to"] = item.get("in_reply_to")
            row["unresolved"] = item.get("unresolved")
        summary = summarise(record, rows)
        # "comments" holds the list below, so the count of changes.csv is "comment_count" here.
        summary["comment_count"] = summary.pop("comments")
        changes.append({**summary, "comments": rows})
    changes.sort(key=lambda c: c["change"])

    path = OUT / "discussions.json.gz"
    # mtime=0 makes the file identical on every run with the same data.
    with gzip.GzipFile(path, "wb", mtime=0) as handle:
        handle.write(json.dumps(changes, ensure_ascii=False, indent=1).encode("utf-8"))
    print(f"{len(changes)} changes, {sum(len(c['comments']) for c in changes):,} comments: {path}")


if __name__ == "__main__":
    main()
