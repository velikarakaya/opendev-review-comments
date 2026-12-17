#!/usr/bin/env python3
"""Draw a random set of comments for a manual check of the human/author/bot labels.

From the changes in the primary analysis it draws 90 comments counted as human review,
20 counted as human non-review (CI commands and acknowledgements), 40 by the change's
author, and 50 by bots (25 from the Comments tab, 25 change messages, because CI
messages would otherwise fill the bot sample). Rows are shuffled and the script's labels
are left out, so the check is blind. Change owner and patch-set uploader names are shown
so the labeller can tell reviewer comments from author replies without opening Gerrit.
The labels are saved separately in data/raw/november/audit_key.csv, which is not in Git:
do not open it before labelling.
"""
import random

from download_all import OUT, RAW, load, read_records
from label_sample import (
    comment_rows, excluded_because, find_uploaders, is_human, is_human_review, redact, write_csv)

SEED = 20261218
AUDIT = OUT / "audit_200.csv"
KEY = RAW / "audit_key.csv"
MAX_TEXT = 2000


def group(row):
    if row["is_bot"]:
        return "bot message" if row["kind"] == "message" else "bot comment"
    if row["by_author"]:
        return "author"
    if is_human_review(row):
        return "human review"
    return "human, not review content" if is_human(row) else None


def account_names(messages):
    """Map Gerrit account IDs to redacted display names."""
    names = {}
    for msgs in messages.values():
        for m in msgs:
            author = m.get("author")
            if author and "_account_id" in author:
                names[author["_account_id"]] = redact(
                    author.get("display_name") or author.get("name", ""))
    return names


def uploaders_for(record):
    """Return patch-set uploaders from revisions/ when present, else from messages."""
    rev_path = RAW / "revisions" / f"{record['change']['_number']}.json"
    if rev_path.exists():
        return {r["number"]: r["uploader"] for r in load(rev_path)}
    return find_uploaders(record["change"]["messages"])


def patch_sets_by_id(record):
    """Map each comment/message ID on a change to its patch set number."""
    by_id = {}
    for comments in record["inline_comments"].values():
        for c in comments:
            by_id[c["id"]] = c.get("patch_set")
    for m in record["change"]["messages"]:
        by_id.setdefault(m["id"], m.get("_revision_number"))
    return by_id


def main():
    if AUDIT.exists():
        raise SystemExit(f"{AUDIT} exists; it may hold your answers. Move it away first.")
    changes = [c for c in load(RAW / "changes.json") if not excluded_because(c)]
    messages = load(RAW / "messages.json")
    names = account_names(messages)

    rows = []
    for record in read_records(changes, messages):
        owner_id = record["change"]["owner"]["_account_id"]
        owner_name = names.get(owner_id, str(owner_id))
        uploaders = uploaders_for(record)
        patch_sets = patch_sets_by_id(record)
        for row in comment_rows(record):
            ps = patch_sets.get(row["id"])
            uploader_id = uploaders.get(ps)
            uploader_name = names.get(uploader_id, str(uploader_id)) if uploader_id else ""
            row["change_owner"] = owner_name
            row["patch_set_uploader"] = uploader_name
            rows.append(row)

    by_group = {}
    for row in rows:
        by_group.setdefault(group(row), []).append(row)

    rng = random.Random(SEED)
    sizes = {
        "human review": 90,
        "human, not review content": 20,
        "author": 40,
        "bot comment": 25,
        "bot message": 25,
    }
    drawn = [(name, row) for name, size in sizes.items()
             for row in rng.sample(by_group[name], size)]
    rng.shuffle(drawn)

    audit, key = [], []
    for number, (name, row) in enumerate(drawn, 1):
        text = row["text"] if len(row["text"]) <= MAX_TEXT else row["text"][:MAX_TEXT] + " [...]"
        audit.append({
            "audit_id": number,
            "url": row["url"],
            "change": row["change"],
            "kind": row["kind"],
            "file": row["file"],
            "date": row["date"],
            "author": row["author"],
            "change_owner": row["change_owner"],
            "patch_set_uploader": row["patch_set_uploader"],
            "text": text,
            "your_label": "",
            "note": "",
        })
        key.append({"audit_id": number, "id": row["id"], "script_label": name})
    write_csv(AUDIT, audit)
    write_csv(KEY, key)
    print(f"{len(audit)} comments written to {AUDIT}; labels kept in {KEY}")
    print({name: len(by_group.get(name, [])) for name in sizes}, "comments in each group")


if __name__ == "__main__":
    main()
