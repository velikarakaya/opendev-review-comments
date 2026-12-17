#!/usr/bin/env python3
"""Draw a random set of comments for a manual check of the human/author/bot labels.

From the changes in the primary analysis it draws 100 comments counted as human review,
50 by the change's author and 50 by bots (25 from the Comments tab, 25 change messages,
because CI messages would otherwise fill the bot sample). Rows are shuffled and the
script's labels are left out, so the check is blind. The labels are saved separately in
data/raw/november/audit_key.csv, which is not in Git: do not open it before labelling.
"""
import csv
import random

from download_all import OUT, RAW, load, read_records
from label_sample import comment_rows, excluded_because, is_human, is_human_review, write_csv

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


def main():
    if AUDIT.exists():
        raise SystemExit(f"{AUDIT} exists; it may hold your answers. Move it away first.")
    changes = [c for c in load(RAW / "changes.json") if not excluded_because(c)]
    rows = [r for record in read_records(changes, load(RAW / "messages.json"))
            for r in comment_rows(record)]
    by_group = {}
    for row in rows:
        by_group.setdefault(group(row), []).append(row)

    rng = random.Random(SEED)
    sizes = {"human review": 100, "author": 50, "bot comment": 25, "bot message": 25}
    drawn = [(name, row) for name, size in sizes.items()
             for row in rng.sample(by_group[name], size)]
    rng.shuffle(drawn)

    audit, key = [], []
    for number, (name, row) in enumerate(drawn, 1):
        text = row["text"] if len(row["text"]) <= MAX_TEXT else row["text"][:MAX_TEXT] + " [...]"
        audit.append({"audit_id": number, "url": row["url"], "change": row["change"],
                      "kind": row["kind"], "file": row["file"], "date": row["date"],
                      "author": row["author"], "text": text, "your_label": "", "note": ""})
        key.append({"audit_id": number, "id": row["id"], "script_label": name})
    write_csv(AUDIT, audit)
    write_csv(KEY, key)
    print(f"{len(audit)} comments written to {AUDIT}; labels kept in {KEY}")
    print({name: len(by_group.get(name, [])) for name in sizes}, "comments in each group")


if __name__ == "__main__":
    main()
