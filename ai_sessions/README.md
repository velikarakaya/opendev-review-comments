# AI Assistant Sessions

AI assistants were used in this project. As the submission guidelines ask, the prompts and trajectories are kept here.

| Assistant | Used for | Files |
|---|---|---|
| **Claude Code** (Claude Opus) | Data collection, comment rules, analysis, figures, case selection, hand-check pages, report | [`claude_code/prompts.md`](claude_code/prompts.md): every prompt typed, in order<br>[`claude_code/trajectory.md`](claude_code/trajectory.md): prompts, replies, tool calls and shortened tool results<br>[`claude_code/session.jsonl.gz`](claude_code/session.jsonl.gz): the full transcript, main session and subagents |
| **Antigravity** (Google DeepMind) | Independent blind replication & comparison, `recheck` confounder & plot/model audit, 6-case setup, and `REPORT.md` / `README.md` drafting | [`antigravity/prompts.md`](antigravity/prompts.md): every prompt typed, in order<br>[`antigravity/trajectory.md`](antigravity/trajectory.md): prompts, replies, tool calls and shortened tool results<br>[`antigravity/session.jsonl.gz`](antigravity/session.jsonl.gz): the full redacted transcript |
| **Antigravity** (Google DeepMind — review session) | Early repository evaluation & code review, comment/file rule fixes, blind audit UI update, H5 operational definition, and unfiltered total distribution plot | [`antigravity_review/prompts.md`](antigravity_review/prompts.md): every prompt typed, in order<br>[`antigravity_review/trajectory.md`](antigravity_review/trajectory.md): prompts, replies, tool calls and shortened tool results<br>[`antigravity_review/session.jsonl.gz`](antigravity_review/session.jsonl.gz): the full redacted transcript |

The Claude Code transcript includes the summaries written when the conversation was compacted to free context. Each summary is marked in `trajectory.md`.

## How the exports were made

```bash
REDACT="word1,word2" python3 scripts/export_ai_sessions.py
PYTHONPATH=scripts python3 scripts/export_antigravity_session.py
PYTHONPATH=scripts python3 scripts/export_antigravity_session.py \
  --conversation-id 92d83de5-29c7-48d5-b062-8a28289a8b42 \
  --out ai_sessions/antigravity_review
```

`scripts/export_ai_sessions.py` reads the Claude Code transcripts of this project and writes `claude_code/`; `scripts/export_antigravity_session.py` reads the Antigravity transcript (`transcript_full.jsonl`) and writes `antigravity/` using the exact same redaction and verification checks.

## Redactions

- Every email address is replaced by `[email removed]`. This covers the user's and OpenDev developers' addresses, which appeared in downloaded data.
- Words given in `REDACT` (parts of the user's email) are replaced by `[removed]`.
- Any text that mentions one of the 200 comments of the blind audit key (`data/raw/november/audit_key.csv`) is removed whole (35 texts, 7 of them tool results shown in `trajectory.md`; no prompt), so no audit label can be tied to a comment by its id, change or URL. That audit was later dropped.
- Token, key and password patterns are replaced by `[secret removed]` (none were real credentials).
- Downloaded papers (PDF) and browser screenshots are not exported.
- A `ListConversations` tool output listing unrelated local conversations from other projects is replaced by `[removed: list of other local conversations unrelated to this project]`.
- Secret patterns are removed first, then emails and listed words. The script redacts the decoded JSON (keys and values), then searches all three files again, as written and decoded, and deletes them if any email, listed word, secret pattern or audit comment id is left. Without the audit key it stops.
