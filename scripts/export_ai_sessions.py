#!/usr/bin/env python3
"""Export the Claude Code session(s) of this project to ai_sessions/claude_code/.

Writes:
  prompts.md        every message the user typed, in order
  trajectory.md     the readable session: prompts, the assistant's text, each tool call and a
                    shortened tool result
  session.jsonl.gz  the full transcripts (main session and subagents), redacted

Redaction: every email address becomes "[email removed]", the labels of the blind audit
key (data/raw/november/audit_key.csv) are removed, and so is every word listed, comma-separated,
in the environment variable REDACT (for example the part of an email before the @). Downloaded papers (PDF) and screenshots
are not exported.

Run from the repository root: python3 scripts/export_ai_sessions.py
"""
import csv
import os
import gzip
import json
import re
from pathlib import Path

SESSIONS = Path.home() / ".claude/projects/-Users-Veli--Desktop-opendev-review-comments"
OUT = Path("ai_sessions/claude_code")
EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
SHORT = 1500  # characters kept of a tool call or tool result in trajectory.md


def audit_pairs():
    key = Path("data/raw/november/audit_key.csv")
    if not key.exists():
        return []
    return [(r["id"], r["script_label"]) for r in csv.DictReader(key.open(encoding="utf-8"))]


def redactor():
    pairs = audit_pairs()
    words = [w.strip() for w in os.environ.get("REDACT", "").split(",") if w.strip()]

    def redact(text):
        text = EMAIL.sub("[email removed]", text)
        for word in words:
            text = re.sub(re.escape(word), "[removed]", text, flags=re.I)
        for comment_id, label in pairs:
            text = text.replace(f"{comment_id},{label}", f"{comment_id},[audit label removed]")
            text = text.replace(f'"{comment_id}","{label}"', f'"{comment_id}","[audit label removed]"')
        return text
    return redact


def transcripts():
    """Main session files first (oldest first), then their subagents."""
    mains = sorted(SESSIONS.glob("*.jsonl"), key=lambda p: p.stat().st_mtime)
    for main in mains:
        yield main
        yield from sorted((SESSIONS / main.stem / "subagents").glob("*.jsonl"))


def text_of(content):
    if isinstance(content, str):
        return content
    parts = []
    for block in content or []:
        if block.get("type") == "text":
            parts.append(block["text"])
        elif block.get("type") == "tool_result":
            parts.append(text_of(block.get("content")))
    return "\n".join(p for p in parts if p)


def short(text):
    return text if len(text) <= SHORT else text[:SHORT] + f"\n… [{len(text) - SHORT:,} more characters]"


def is_typed_prompt(record):
    """A message the user typed (not a tool result, not text the harness adds)."""
    message = record.get("message", {})
    if record.get("type") != "user" or record.get("isMeta") or record.get("isCompactSummary"):
        return False
    content = message.get("content")
    if isinstance(content, list) and any(b.get("type") == "tool_result" for b in content):
        return False
    text = text_of(content).strip()
    return bool(text) and not text.startswith(("<command-", "<local-command", "Caveat:"))


def main():
    redact = redactor()
    OUT.mkdir(parents=True, exist_ok=True)
    prompts, steps = [], []
    with gzip.open(OUT / "session.jsonl.gz", "wt", encoding="utf-8") as raw:
        for path in transcripts():
            agent = "subagent " + path.stem if path.parent.name == "subagents" else "main session"
            steps.append(f"\n\n# {agent} ({path.stem})\n")
            for line in path.open(encoding="utf-8"):
                raw.write(redact(line))
                record = json.loads(line)
                message = record.get("message", {})
                when = record.get("timestamp", "")[:16].replace("T", " ")
                if record.get("isCompactSummary"):
                    steps.append(f"\n---\n*[{when}] The conversation was summarised here to free context.*\n")
                    continue
                if is_typed_prompt(record):
                    text = redact(text_of(message.get("content")).strip())
                    if agent == "main session":
                        prompts.append(f"### {when}\n\n{text}\n")
                    steps.append(f"\n---\n**User** [{when}]\n\n{text}\n")
                elif record.get("type") == "assistant":
                    for block in message.get("content") or []:
                        if block.get("type") == "text" and block["text"].strip():
                            steps.append(f"\n**Assistant** [{when}]\n\n{redact(block['text'].strip())}\n")
                        elif block.get("type") == "tool_use":
                            call = json.dumps(block.get("input", {}), ensure_ascii=False, indent=1)
                            steps.append(f"\n*Tool call: {block['name']}*\n```\n{short(redact(call))}\n```\n")
                elif record.get("type") == "user":
                    result = text_of(message.get("content")).strip()
                    if result:
                        steps.append(f"\n*Tool result:*\n```\n{short(redact(result)).replace('```', '`‵`')}\n```\n")
    header = ("# Prompts typed in Claude Code\n\nEvery message the user typed in the main session, in order "
              "(times in UTC). Emails are removed.\n\n")
    (OUT / "prompts.md").write_text(header + "\n".join(prompts), encoding="utf-8")
    (OUT / "trajectory.md").write_text(
        "# Claude Code trajectory\n\nPrompts, the assistant's replies, tool calls and shortened tool results "
        f"(first {SHORT:,} characters). The full record is session.jsonl.gz. Emails are removed.\n"
        + "".join(steps), encoding="utf-8")
    print(f"{len(prompts)} prompts; wrote {OUT}/prompts.md, trajectory.md, session.jsonl.gz")


if __name__ == "__main__":
    main()
