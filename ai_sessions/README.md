# AI Assistant Sessions

AI assistants were used during this project. Per the submission guidelines, copies of the prompts and session trajectories are archived in this directory before publishing to GitHub.

## Sessions to Include Before Pushing

| Assistant | Role in Project | Target Export File | Status |
|---|---|---|---|
| **Claude Code** | Primary data collection, rule auditing, statistical modeling, sensitivity checks, and hand-check server | `ai_sessions/claude_code_session.md` (or `.jsonl`) | Pending export & redaction check |
| **Antigravity (Google DeepMind)** | Independent blind replication/comparison, `recheck` confounder & plot bug audit, case-study setup, and `REPORT.md` / `README.md` drafting | `ai_sessions/antigravity_session.md` (or `.jsonl`) | Pending export & redaction check |

## Redaction Checklist (Verify Before Pushing)

- [ ] Remove any personal email addresses, API tokens, or credentials if present.
- [ ] Verify no private local paths outside this repository leak sensitive information (or note any redactions below).
- [ ] Confirm file sizes stay well below GitHub's 100 MB file limit (compress large `.jsonl` logs with `gzip` if needed).

## Redaction Notes

*(Record any redactions made during export here.)*
