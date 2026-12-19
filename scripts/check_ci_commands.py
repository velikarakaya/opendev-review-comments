#!/usr/bin/env python3
"""Check the comments that start with a CI command ("recheck", ...) but carry more text.

The rules leave such a comment out of the count whole, with no exceptions (decided
2026-12-19, as in Maipradit et al. 2023 and Brus et al. 2025). This lists every
change-level comment by a person that starts with a CI command, sorts them into three
groups (command only, a reason on the same line, more lines), and writes the ones with
more lines to data/november/ci_commands_check.csv, so the report can say what was left out.

Run from the repository root: .venv/bin/python scripts/check_ci_commands.py
"""
import re
from pathlib import Path

import pandas as pd

from comment_rules import CI_COMMAND

DATA = Path("data/november")
COMMAND_ONLY = re.compile(r"^(?:recheck|reverify|regate|check[ -]experimental|run-\S.*)$", re.I)
# Words that may point to review in the text after the command (only to sort the list).
REVIEW_WORDS = re.compile(r"\b(?:lgtm|nit|looks good|should|could you|please|suggest|why|instead|"
                          r"typo|refactor|approve|\+1|\+2|-1|code|review)\b", re.I)


def main():
    comments = pd.read_csv(DATA / "comments.csv")
    changes = pd.read_csv(DATA / "changes.csv")
    primary = set(changes[changes.excluded.isna()].change)
    text = comments.text.fillna("").str.strip()
    ci = comments[~comments.is_bot & (comments.kind != "inline") & comments.change.isin(primary)
                  & text.map(lambda t: bool(CI_COMMAND.match(t)))].copy()
    lines = ci.text.fillna("").str.strip().str.split("\n")
    first, rest = lines.str[0].str.strip(), lines.str[1:].str.join("\n").str.strip()
    ci["group"] = "the command only"
    ci.loc[~first.str.match(COMMAND_ONLY) & (rest == ""), "group"] = "command and a reason on the same line"
    ci.loc[rest != "", "group"] = "more lines after the command"
    print(f"{len(ci):,} comments by people that start with a CI command (primary reports)")
    print(ci.group.value_counts().to_string())

    more = ci[rest != ""].assign(after=rest[rest != ""])
    more["review_words"] = more.after.str.contains(REVIEW_WORDS)
    more["words_after"] = more.after.str.split().str.len()
    more = more.sort_values(["review_words", "words_after"], ascending=False)
    out = DATA / "ci_commands_check.csv"
    more[["id", "change", "url", "author", "by_author", "review_words", "words_after", "text"]].to_csv(out, index=False)
    print(f"{len(more)} with more lines ({more.review_words.sum()} with a review-like word): {out}")


if __name__ == "__main__":
    main()
