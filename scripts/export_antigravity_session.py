#!/usr/bin/env python3
"""Export the Antigravity session of this project to ai_sessions/antigravity/.

Writes (matching the layout and redaction rules of scripts/export_ai_sessions.py):
  prompts.md        every message the user typed, in order (UTC)
  trajectory.md     readable session: prompts, assistant replies, tool calls, and
                    shortened tool results (first 1,500 characters)
  session.jsonl.gz  full redacted transcript JSONL

Redaction: secret patterns are removed first, then every email address becomes
"[email removed]", any text mentioning a comment id of the blind audit key
(data/raw/november/audit_key.csv) is removed whole, and every comma-separated word in
the REDACT environment variable becomes "[removed]". Images/media files are not exported.

Run from the repository root:
  python3 scripts/export_antigravity_session.py
  REDACT="word1,word2" python3 scripts/export_antigravity_session.py
"""
import argparse
import gzip
import json
import os
import re
import sys
from pathlib import Path

from export_ai_sessions import EMAIL, SECRETS, SHORT, audit_ids_left, redactor, short, strings

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "ai_sessions/antigravity"
DEFAULT_CONVERSATION_ID = "7cc71957-de52-46b9-8c2f-600683d1c51f"
DEFAULT_TRANSCRIPT = (
    Path.home()
    / ".gemini/antigravity/brain"
    / DEFAULT_CONVERSATION_ID
    / ".system_generated/logs/transcript_full.jsonl"
)

USER_REQ_RE = re.compile(r"<USER_REQUEST>\s*(.*?)\s*</USER_REQUEST>", re.S)
META_RE = re.compile(r"<ADDITIONAL_METADATA>.*?</ADDITIONAL_METADATA>", re.S)
OTHER_CONVS_RE = re.compile(r'\{"conversations":\[[^\n]*')


def redact_values(value, redact):
    """Redact every decoded string inside a JSON record."""
    if isinstance(value, str):
        value = OTHER_CONVS_RE.sub(
            "[removed: list of other local conversations unrelated to this project]", value
        )
        return redact(value)
    if isinstance(value, list):
        return [redact_values(v, redact) for v in value]
    if isinstance(value, dict):
        return {redact(k): redact_values(v, redact) for k, v in value.items()}
    return value


def extract_user_prompt(content):
    """Extract the typed user request text from a USER_INPUT record."""
    text = (content or "").strip()
    m = USER_REQ_RE.search(text)
    if m:
        return m.group(1).strip()
    text = META_RE.sub("", text).strip()
    if text.startswith("<USER_REQUEST>"):
        text = text[len("<USER_REQUEST>"):].strip()
    return text


def check_exported(out, redact):
    """Search the written files (including decoded JSON) and fail if anything sensitive remains."""
    texts = [(out / name).read_text(encoding="utf-8") for name in ("prompts.md", "trajectory.md")]
    with gzip.open(out / "session.jsonl.gz", "rt", encoding="utf-8") as raw:
        lines = [line for line in raw.read().split("\n") if line]
    texts.append("\n".join(lines))
    texts.append("\n".join(s for line in lines for s in strings(json.loads(line))))
    words = [w.strip() for w in os.environ.get("REDACT", "").split(",") if w.strip()]
    problems = []
    for text in texts:
        problems += [f"email {m}" for m in EMAIL.findall(text)]
        problems += [f"word {w}" for w in words if w.lower() in text.lower()]
        problems += [f"secret {m.group()[:12]}..." for p in SECRETS for m in p.finditer(text)]
        problems += [f"audit id {i}" for i in audit_ids_left(text, redact.pairs)]
        if OTHER_CONVS_RE.search(text):
            problems.append("unrelated local conversations list")
    if problems:
        for name in ("prompts.md", "trajectory.md", "session.jsonl.gz"):
            (out / name).unlink(missing_ok=True)
        sys.exit(f"Export removed: {len(problems)} items left, e.g. {problems[:5]}")
    print("Checked: no email, REDACT word, secret pattern, audit comment id, or unrelated conversation list left.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--transcript", type=Path, default=None)
    parser.add_argument("--conversation-id", default=DEFAULT_CONVERSATION_ID)
    parser.add_argument("--out", type=Path, default=OUT)
    args = parser.parse_args()

    transcript = args.transcript or (
        Path.home()
        / ".gemini/antigravity/brain"
        / args.conversation_id
        / ".system_generated/logs/transcript_full.jsonl"
    )
    out = args.out

    if not transcript.exists():
        sys.exit(f"Transcript not found: {transcript}")

    redact = redactor()
    out.mkdir(parents=True, exist_ok=True)

    prompts = []
    steps = [f"\n\n# main session ({args.conversation_id})\n"]

    with gzip.open(out / "session.jsonl.gz", "wt", encoding="utf-8") as raw:
        for line in transcript.open(encoding="utf-8"):
            if not line.strip():
                continue
            record = redact_values(json.loads(line), redact)
            raw.write(json.dumps(record, ensure_ascii=False) + "\n")

            rtype = record.get("type")
            when = (record.get("created_at") or "")[:16].replace("T", " ")

            if rtype == "USER_INPUT":
                text = extract_user_prompt(record.get("content", ""))
                if text:
                    prompts.append(f"### {when}\n\n{text}\n")
                    steps.append(f"\n---\n**User** [{when}]\n\n{text}\n")
            elif rtype == "PLANNER_RESPONSE":
                reply = (record.get("content") or "").strip()
                if reply:
                    steps.append(f"\n**Assistant** [{when}]\n\n{reply}\n")
                for tc in record.get("tool_calls") or []:
                    name = tc.get("name", "unknown")
                    call = json.dumps(tc.get("args", {}), ensure_ascii=False, indent=1)
                    steps.append(f"\n*Tool call: {name}*\n```\n{short(call).replace('```', '`‵`')}\n```\n")
            elif rtype == "GENERIC":
                result = (record.get("content") or "").strip()
                if result:
                    steps.append(f"\n*Tool result:*\n```\n{short(result).replace('```', '`‵`')}\n```\n")
            elif rtype == "SYSTEM_MESSAGE":
                msg = (record.get("content") or "").strip()
                if msg:
                    steps.append(f"\n*System notification [{when}]:*\n```\n{short(msg).replace('```', '`‵`')}\n```\n")

    header = (
        "# Prompts typed in Antigravity\n\n"
        "Every message the user typed in the main Antigravity session, in order "
        "(times in UTC). Emails are removed.\n\n"
    )
    (out / "prompts.md").write_text(header + "\n".join(prompts), encoding="utf-8")
    (out / "trajectory.md").write_text(
        "# Antigravity trajectory\n\n"
        "Prompts, the assistant's replies, tool calls and shortened tool results "
        f"(first {SHORT:,} characters). The full record is session.jsonl.gz. Emails are removed.\n"
        + "".join(steps),
        encoding="utf-8",
    )

    check_exported(out, redact)
    print(f"{len(prompts)} prompts; wrote {out}/prompts.md, trajectory.md, session.jsonl.gz")


if __name__ == "__main__":
    main()
