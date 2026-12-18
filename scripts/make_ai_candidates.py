#!/usr/bin/env python3
"""List reviewer comments that mention AI but carry no fixed AI marker (M1, M2).

Writes data/november/ai_m3_candidates.csv for labelling by hand (DECISIONS.md, "AI group
and test plan"): does the comment say that it was written by an AI tool (M3)?
"""
import csv
import re

from label_sample import AI_MARKER

COMMENTS = "data/november/comments.csv"
OUT = "data/november/ai_m3_candidates.csv"
# Wide on purpose: every hit is read by hand, so a false hit costs only a click.
MENTIONS_AI = re.compile(
    r"\b(?:AI|LLMs?|Claude|Copilot|Cursor|ChatGPT|GPT-?\d*|Gemini|OpenCode|Codex|Kiro"
    r"|Sonnet|Opus)\b|Assisted-By|Generated-By|assistant\b", re.I)


def main():
    with open(COMMENTS, newline="", encoding="utf-8") as handle:
        rows = [r for r in csv.DictReader(handle)
                if r["is_bot"] == "False" and r["by_author"] == "False"
                and not AI_MARKER.match(r["text"]) and MENTIONS_AI.search(r["text"])]
    columns = ["id", "url", "change", "kind", "file", "date", "author", "text"]
    with open(OUT, "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)
    print(f"{len(rows)} comments to read: {OUT}")


if __name__ == "__main__":
    main()
