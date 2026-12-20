#!/usr/bin/env python3
"""Export the Claude Code session(s) of this project to ai_sessions/claude_code/.

Writes:
  prompts.md        every message the user typed, in order
  trajectory.md     the readable session: prompts, the assistant's text, each tool call and a
                    shortened tool result
  session.jsonl.gz  the full transcripts (main session and subagents), redacted

Redaction: secret patterns are removed first, then every email address becomes "[email
removed]", any text (a message, tool call, tool result or JSON value) that mentions a comment id of the
blind audit key (data/raw/november/audit_key.csv) is removed whole, so no audit label can be
tied to a comment by its id, change number or URL, and so is every word listed, comma-separated,
in the environment variable REDACT (for example the part of an email before the @). Downloaded papers (PDF) and screenshots
are not exported.

Run from the repository root: python3 scripts/export_ai_sessions.py
"""
import csv
import os
import sys
import gzip
import json
import re
from pathlib import Path

SESSIONS = Path.home() / ".claude/projects/-Users-Veli--Desktop-opendev-review-comments"
ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "ai_sessions/claude_code"
AUDIT_KEY = ROOT / "data/raw/november/audit_key.csv"
EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
# Credentials, in case any reached a transcript (none were found on 2026-12-20).
SECRETS = [
    re.compile(r"\b(?:gh[pousr]_[A-Za-z0-9]{20,}|github_pat_\w{20,}|sk-ant-[\w-]{20,}|sk-[A-Za-z0-9]{32,}"
               r"|AKIA[0-9A-Z]{16}|xox[abpr]-[\w-]{10,})"),
    re.compile(r"(?i)(?:authorization:\s*|bearer\s+)[A-Za-z0-9._~+/=-]{16,}"),
    re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----.*?-----END [A-Z ]*PRIVATE KEY-----", re.S),
    re.compile(r"(?<=://)[^/\s:@]+:[^/\s@]+(?=@)"),  # user:password@ in URLs
    re.compile(r"(?i)\b(?:[A-Z_]*(?:TOKEN|SECRET|API_KEY|PASSWORD|PASSWD))\s*=\s*\S+"),
]
SHORT = 1500  # characters kept of a tool call or tool result in trajectory.md


def audit_pairs():
    """The blind audit key. Exporting without it could leak its labels, so it is required."""
    if not AUDIT_KEY.exists():
        sys.exit(f"Missing {AUDIT_KEY}: the audit labels cannot be removed without it.")
    pairs = [(r["id"], r["script_label"]) for r in csv.DictReader(AUDIT_KEY.open(encoding="utf-8"))]
    if not pairs:
        sys.exit(f"{AUDIT_KEY} is empty.")
    return pairs


def audit_ids_left(text, pairs):
    found = {m.group().lower() for m in re.finditer("|".join(re.escape(i) for i, _ in pairs), text, re.I)}
    return sorted(found)


def redactor():
    pairs = audit_pairs()
    words = [w.strip() for w in os.environ.get("REDACT", "").split(",") if w.strip()]
    ids = re.compile("|".join(re.escape(i) for i, _ in pairs), re.I)  # one pass for all audit ids

    def redact(text):
        if ids.search(text):  # audit-key data: drop the whole text, labels and identifiers with it
            return "[removed: this text mentioned comments of the blind audit key]"
        for pattern in SECRETS:  # first, so no later replacement can break a secret apart
            text = pattern.sub("[secret removed]", text)
        text = EMAIL.sub("[email removed]", text)
        for word in words:
            text = re.sub(re.escape(word), "[removed]", text, flags=re.I)
        return text
    redact.pairs = pairs
    return redact


def redact_values(value, redact):
    """Redact every decoded string inside a JSON record."""
    if isinstance(value, str):
        return redact(value)
    if isinstance(value, list):
        return [redact_values(v, redact) for v in value]
    if isinstance(value, dict):
        return {redact(k): redact_values(v, redact) for k, v in value.items()}
    return value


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
                record = redact_values(json.loads(line), redact)
                raw.write(json.dumps(record, ensure_ascii=False) + "\n")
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
    check(redact)
    print(f"{len(prompts)} prompts; wrote {OUT}/prompts.md, trajectory.md, session.jsonl.gz")


def strings(value):
    if isinstance(value, str):
        yield value
    elif isinstance(value, list):
        for v in value:
            yield from strings(v)
    elif isinstance(value, dict):
        for k, v in value.items():
            yield k
            yield from strings(v)


def check(redact):
    """Search the written files (the JSON decoded) and fail if anything is left."""
    texts = [(OUT / name).read_text(encoding="utf-8") for name in ("prompts.md", "trajectory.md")]
    with gzip.open(OUT / "session.jsonl.gz", "rt", encoding="utf-8") as raw:
        lines = [line for line in raw.read().split("\n") if line]  # not splitlines: JSON strings hold U+2028
    texts.append("\n".join(lines))  # the JSON text as written
    texts.append("\n".join(s for line in lines for s in strings(json.loads(line))))  # decoded keys and values
    words = [w.strip() for w in os.environ.get("REDACT", "").split(",") if w.strip()]
    problems = []
    for text in texts:
        problems += [f"email {m}" for m in EMAIL.findall(text)]
        problems += [f"word {w}" for w in words if w.lower() in text.lower()]
        problems += [f"secret {m.group()[:12]}..." for p in SECRETS for m in p.finditer(text)]
        problems += [f"audit id {i}" for i in audit_ids_left(text, redact.pairs)]
    if problems:
        for name in ("prompts.md", "trajectory.md", "session.jsonl.gz"):
            (OUT / name).unlink()
        sys.exit(f"Export removed: {len(problems)} items left, e.g. {problems[:5]}")
    print("Checked: no email, REDACT word, secret pattern or audit comment id left.")


if __name__ == "__main__":
    main()
