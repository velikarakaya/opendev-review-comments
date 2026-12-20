#!/usr/bin/env python3
"""One page for all hand checks, one tab per check; every label is saved as you click.

    python3 scripts/label_server.py      then open http://127.0.0.1:8770

Each label and note is written at once to data/november/hand_checks.json, so nothing is
lost if the browser closes. Stop the server with Ctrl+C. It only listens on this computer.
"""
import csv
import json
import os
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

DATA = Path("data/november")
SAVED = DATA / "hand_checks.json"
PORT = 8770
MAX_NOTE = 2000

# The checks, in the order to do them. "show" lists the columns printed above the text.
TASKS = [
    {
        "key": "decisions",
        "csv": "decision_list.csv",
        "title": "0. Decision list",
        "question": "Read the decision. Keep it as it is, or change it (say how in the note)?",
        "id": "id",
        "show": ["id", "topic", "when", "who", "record"],
        "text": "decision",
        "links": [],
        "labels": [
            ["K", "Keep"],
            ["C", "Change (say how in the note)"],
            ["?", "Not sure, discuss"],
        ],
    },
    {
        "key": "bot_accounts",
        "csv": "bot_accounts_check.csv",
        "title": "1. Bot accounts",
        "question": "Is every comment we labelled bot from this account really automated?",
        "id": "account_id",
        "show": ["name", "account_id", "bot_comments", "human_comments",
                 "labelled_bot_because"],
        "text": None,
        "links": ["account_link", "example_comment"],
        "labels": [
            ["B", "Bot: an automated account or CI system"],
            ["H", "Human: a person, so its comments are wrongly labelled bot"],
            ["M", "Mixed: a person who also posts CI results (check the example)"],
            ["?", "Can't tell"],
        ],
    },
    {
        "key": "variables",
        "csv": "variables_check_5.csv",
        "title": "2. Variables",
        "question": "Open the change. Do these values match what Gerrit shows? "
                    "Write any value that is wrong in the note.",
        "id": "change",
        "show": ["project", "status", "branch", "created", "closed_at", "days_open",
                 "patch_sets", "lines_first", "files_first", "lines_final", "files_final",
                 "has_test_first", "no_code_first", "message_words", "bug_link",
                 "short_no_rationale", "zuul_failed_any", "zuul_failed_final", "ready_at",
                 "first_human_review_at", "hours_to_first_review", "first_review_patch_set",
                 "first_round_human_comments", "newcomer_project", "newcomer_opendev"],
        "text": None,
        "links": ["url"],
        "labels": [
            ["C", "Correct: every value matches"],
            ["W", "Wrong: at least one value is wrong (say which in the note)"],
            ["?", "Can't tell"],
        ],
    },
    {
        "key": "h3b",
        "csv": "h3b_sample_50.csv",
        "title": "3. H3b commit messages",
        "question": "Does this commit message give a rationale: why the change is needed?",
        "id": "change",
        "show": ["project", "change"],
        "text": "message",
        "links": ["url"],
        "labels": [
            ["Y", "Yes: explains why (the problem, the reason or the goal)"],
            ["L", "No explanation, but links a bug or story (Closes-Bug, Story, Task…)"],
            ["N", "Neither: says only what changed"],
            ["?", "Can't tell"],
        ],
    },
    {
        "key": "h4",
        "csv": "h4_check_5.csv",
        "title": "4. H4 core files",
        "question": "Open a file's history link and count its commits in the 12-month window. "
                    "Do the counts match? Write any mismatch in the note.",
        "id": "change",
        "show": ["project", "branch", "core_share"],
        "text": "details",
        "links": ["url"],
        "labels": [
            ["C", "Correct: the counts I checked match"],
            ["W", "Wrong: a count does not match (say which in the note)"],
            ["?", "Can't tell"],
        ],
    },
    {
        "key": "cases",
        "csv": "cases.csv",
        "title": "5. Cases",
        "question": "Open the report and read its comments. Does the hypothesis explain how many "
                    "comments it got? Write in the note what the comments are about.",
        "id": "case_id",
        "show": ["case", "comments", "distribution_label", "hypothesis_text", "hypothesis_result", "rule", "change", "project"],
        "text": "details",
        "links": ["url"],
        "labels": [
            ["Y", "Yes: the hypothesis explains this report's comments"],
            ["N", "No: something else explains them (say what in the note)"],
            ["?", "Can't tell"],
        ],
    },
    {
        "key": "h5_judge",
        "csv": "h5_bot_comments.csv",
        "title": "6. H5 step 1: bot comment",
        "question": "Open the link and read the bot comment with the code or job it is about. "
                    "Do not read the replies yet. Can a developer tell what is wrong, whether it "
                    "applies to this change, and what to do?",
        "id": "comment",
        "show": ["account", "change", "report_left_out", "where"],
        "text": "bot_comment",
        "links": ["url"],
        "labels": [
            ["C", "Clear: what is wrong, whether it applies and what to do are all clear"],
            ["A", "Ambiguous: at least one of the three is unclear (say which in the note)"],
            ["S", "Status or information only"],
            ["?", "Can't tell"],
        ],
    },
    {
        "key": "h5_replies",
        "csv": "h5_bot_comments.csv",
        "title": "7. H5 step 2: replies",
        "question": "Only after step 1: did a person reply in the thread, and was it a follow-up "
                    "question?",
        "id": "comment",
        "show": ["account", "change", "replies_by_people"],
        "text": "human_replies",
        "links": ["url"],
        "labels": [
            ["Q", "Follow-up question: asks what it means, whether it is right, or asks another person"],
            ["R", "Other reply by a person (fix, thanks, \"Done\", recheck)"],
            ["N", "No reply from a person"],
            ["?", "Can't tell"],
        ],
    },
    {
        "key": "reading_topic",
        "csv": "reading_check.csv",
        "title": "9. Reading: topic",
        "question": "What is this review comment mostly about? (docs/reading_codebook.md; if "
                    "several, the one that takes most of the text, else the first in this list)",
        "id": "comment",
        "show": ["change", "project", "where"],
        "text": "text",
        "links": ["url"],
        "labels": [
            ["D", "Design: approach, scope, alternatives, interfaces/APIs/config names, behaviour"],
            ["B", "Correctness: bugs, edge cases, error handling, security, performance"],
            ["T", "Tests or test coverage"],
            ["X", "Documentation and wording: docs, release notes, commit message, typos"],
            ["S", "Style: naming in code, formatting, small clean-ups"],
            ["P", "Process: rebase, dependencies, backports, CI jobs, rechecks, who reviews"],
            ["A", "Acknowledgement only: LGTM, thanks, done"],
            ["O", "Other or cannot tell"],
        ],
    },
    {
        "key": "reading_content",
        "csv": "reading_check.csv",
        "title": "10. Reading: content",
        "question": "Does the comment ask for tests, ask the author why, or mention CI? "
                    "If more than one, choose M and name them in the note.",
        "id": "comment",
        "show": ["change", "project", "where"],
        "text": "text",
        "links": ["url"],
        "labels": [
            ["N", "None of these"],
            ["T", "Asks to add, change or run tests, or whether a test covers it"],
            ["W", "Asks the author to justify the change or the way it is done"],
            ["C", "Mentions a CI job, CI result or failure, CI log or recheck"],
            ["M", "More than one (name them in the note: T, W, C)"],
        ],
    },
]


def load_rows(task):
    path = DATA / task["csv"]
    if not path.exists():
        return []
    with path.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    # Cases: only those in the report (in_report), as decided 2026-12-20.
    return [r for r in rows if r.get("in_report", "True") == "True"]


def load_saved():
    return json.loads(SAVED.read_text(encoding="utf-8")) if SAVED.exists() else {}


def save(task_key, row_id, label, note):
    saved = load_saved()
    saved.setdefault(task_key, {})[row_id] = {
        "label": label, "note": note,
        "saved_at": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S"),
    }
    partial = SAVED.with_suffix(".tmp")
    partial.write_text(json.dumps(saved, ensure_ascii=False, indent=1, sort_keys=True),
                       encoding="utf-8")
    os.replace(partial, SAVED)


def page():
    tasks = [dict(t, rows=load_rows(t)) for t in TASKS]
    data = json.dumps({"tasks": tasks, "saved": load_saved()}, ensure_ascii=False)
    # Escape "<" so that no text can close the script element.
    return TEMPLATE.replace("__DATA__", data.replace("<", "\\u003c"))


class Handler(BaseHTTPRequestHandler):
    def allowed(self):
        # Only this computer, under its own name: blocks other sites (DNS rebinding).
        return self.headers.get("Host") in (f"127.0.0.1:{PORT}", f"localhost:{PORT}")

    def reply(self, status, body, kind="text/plain; charset=utf-8"):
        data = body.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if not self.allowed() or self.path != "/":
            return self.reply(404, "Not found")
        self.reply(200, page(), "text/html; charset=utf-8")

    def do_POST(self):
        # The custom header forces a browser preflight, which this server never answers,
        # so no other site can post here.
        if (not self.allowed() or self.path != "/save"
                or self.headers.get("X-Hand-Check") != "1"):
            return self.reply(403, "Forbidden")
        try:
            length = int(self.headers.get("Content-Length", "0"))
            body = json.loads(self.rfile.read(min(length, 20000)))
            task = next(t for t in TASKS if t["key"] == body["task"])
            ids = {str(r[task["id"]]) for r in load_rows(task)}
            labels = {k for k, _ in task["labels"]} | {""}
            row_id, label, note = str(body["id"]), body["label"], str(body["note"])
            if row_id not in ids or label not in labels or len(note) > MAX_NOTE:
                raise ValueError("unknown row or label")
        except (ValueError, KeyError, StopIteration, TypeError):
            return self.reply(400, "Bad request")
        save(task["key"], row_id, label, note)
        self.reply(200, "Saved")

    def log_message(self, *args):  # keep the terminal quiet
        pass


TEMPLATE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Hand checks</title>
<style>
  :root { color-scheme: light; --bg: #f6f6f4; --card: #fff; --ink: #191919; --muted: #666;
          --line: #dcdcd8; --accent: #257de0; --done: #1f7a35; --warn: #b54708; --code: #f0f0ec; }
  @media (prefers-color-scheme: dark) {
    :root { color-scheme: dark; --bg: #141414; --card: #1e1e1e; --ink: #efefef; --muted: #a0a0a0;
            --line: #3a3a3a; --accent: #338ced; --done: #4cc46a; --warn: #f0a050; --code: #262626; }
  }
  * { box-sizing: border-box; }
  body { margin: 0; background: var(--bg); color: var(--ink);
         font: 15px/1.5 -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif; }
  header { position: sticky; top: 0; z-index: 2; background: var(--bg);
           border-bottom: 1px solid var(--line); padding: 10px 20px 0; }
  .bar { display: flex; gap: 12px; align-items: center; flex-wrap: wrap; max-width: 1200px; margin: 0 auto; }
  h1 { font-size: 17px; margin: 0; }
  .tabs { display: flex; gap: 4px; flex-wrap: wrap; max-width: 1200px; margin: 10px auto 0; }
  .tabs button { border: 1px solid var(--line); border-bottom: none; border-radius: 8px 8px 0 0;
                 background: var(--card); color: var(--muted); padding: 8px 14px; font: inherit; cursor: pointer; }
  .tabs button[aria-selected="true"] { color: var(--ink); font-weight: 600; box-shadow: inset 0 -3px var(--accent); }
  .tabs .count { font-size: 12px; margin-left: 6px; }
  .tabs .count.complete { color: var(--done); }
  main { display: grid; grid-template-columns: minmax(0, 1fr) 280px; gap: 16px;
         max-width: 1200px; margin: 16px auto; padding: 0 20px; }
  @media (max-width: 860px) { main { grid-template-columns: 1fr; } }
  .card { background: var(--card); border: 1px solid var(--line); border-radius: 10px; padding: 16px; }
  .question { font-weight: 600; margin: 0 0 10px; }
  .meta { display: grid; grid-template-columns: max-content 1fr; gap: 2px 12px; font-size: 13px;
          margin-bottom: 12px; overflow-wrap: anywhere; }
  .meta span { color: var(--muted); }
  .text { background: var(--code); border-radius: 8px; padding: 12px 14px; white-space: pre-wrap;
          font: 13px/1.5 ui-monospace, Menlo, monospace; max-height: 55vh; overflow: auto;
          overflow-wrap: anywhere; margin-bottom: 12px; }
  .labels { display: grid; gap: 6px; margin-bottom: 10px; }
  .labels button { text-align: left; padding: 9px 10px; border: 1px solid var(--line); border-radius: 8px;
                   background: var(--card); color: var(--ink); font: inherit; cursor: pointer; }
  .labels button[aria-pressed="true"] { background: var(--accent); color: #fff; border-color: var(--accent); }
  textarea { width: 100%; min-height: 54px; border: 1px solid var(--line); border-radius: 8px;
             background: var(--card); color: var(--ink); font: inherit; padding: 8px; }
  button.plain { padding: 7px 12px; border: 1px solid var(--line); border-radius: 8px;
                 background: var(--card); color: var(--ink); font: inherit; cursor: pointer; }
  .nav { display: flex; gap: 8px; align-items: center; margin-top: 10px; flex-wrap: wrap; }
  button:focus-visible, textarea:focus-visible, a:focus-visible { outline: 2px solid var(--accent); outline-offset: 2px; }
  a { color: var(--accent); }
  .grid { display: grid; grid-template-columns: repeat(10, 1fr); gap: 4px; margin-top: 10px; }
  .grid button { aspect-ratio: 1; border: 1px solid var(--line); border-radius: 5px; background: var(--card);
                 color: var(--muted); font-size: 10px; cursor: pointer; padding: 0; }
  .grid button.labelled { background: var(--done); border-color: var(--done); color: #fff; }
  .grid button.current { outline: 2px solid var(--accent); outline-offset: 1px; }
  aside h2 { font-size: 14px; margin: 0 0 6px; }
  aside p { font-size: 13px; color: var(--muted); }
  .status { font-size: 13px; color: var(--muted); }
  .status.ok { color: var(--done); }
  .status.warn { color: var(--warn); }
  .empty { color: var(--muted); }
  kbd { font: 12px ui-monospace, Menlo, monospace; border: 1px solid var(--line); border-radius: 4px; padding: 0 4px; }
</style>
</head>
<body>
<header>
  <div class="bar"><h1>Hand checks</h1><span id="total" class="status"></span></div>
  <div class="tabs" id="tabs" role="tablist"></div>
</header>
<main>
  <section class="card" id="work" aria-live="polite">
    <p class="question" id="question"></p>
    <div class="meta" id="meta"></div>
    <div class="text" id="text"></div>
    <div class="labels" id="labels" role="group" aria-label="Label"></div>
    <label for="note" class="status">Note</label>
    <textarea id="note"></textarea>
    <div class="nav">
      <button class="plain" id="prev">← Previous</button>
      <button class="plain" id="next">Next →</button>
      <button class="plain" id="next-open">Next unlabelled</button>
      <span id="saved" class="status"></span>
    </div>
  </section>
  <section class="card empty" id="empty" hidden></section>
  <aside class="card">
    <h2>How to use</h2>
    <p>Press a label's key or click it: it is saved at once to
       <code>data/november/hand_checks.json</code> and the page moves on.
       Notes are saved as you type. <kbd>←</kbd> <kbd>→</kbd> move without labelling.</p>
    <h2>Rows</h2>
    <div class="grid" id="grid"></div>
  </aside>
</main>
<script>
const DATA = __DATA__;
const saved = DATA.saved;
let task = DATA.tasks[0];
let current = 0;
let noteTimer = null;
const $ = (id) => document.getElementById(id);

function answers(t) { return saved[t.key] || (saved[t.key] = {}); }
function rowId(t, i) { return String(t.rows[i][t.id]); }
function answer(t, i) { return answers(t)[rowId(t, i)] || { label: "", note: "" }; }
function doneCount(t) { return t.rows.filter((r, i) => answer(t, i).label).length; }

// Every value from the data is set as text, never as HTML.
function drawTabs() {
  const tabs = $("tabs");
  tabs.replaceChildren();
  DATA.tasks.forEach((t) => {
    const b = document.createElement("button");
    b.setAttribute("role", "tab");
    b.setAttribute("aria-selected", String(t === task));
    const c = document.createElement("span");
    const done = doneCount(t);
    c.className = "count" + (t.rows.length && done === t.rows.length ? " complete" : "");
    c.textContent = t.rows.length ? done + "/" + t.rows.length : "not ready";
    b.append(t.title, c);
    b.addEventListener("click", () => openTask(t));
    tabs.appendChild(b);
  });
  const all = DATA.tasks.reduce((n, t) => n + t.rows.length, 0);
  const done = DATA.tasks.reduce((n, t) => n + doneCount(t), 0);
  $("total").textContent = done + " of " + all + " labelled";
}

function openTask(t) {
  task = t;
  const empty = !t.rows.length;
  $("work").hidden = empty;
  $("empty").hidden = !empty;
  $("empty").textContent = "Not ready yet: " + t.csv + " has not been made. Come back later.";
  const labels = $("labels");
  labels.replaceChildren();
  t.labels.forEach(([key, text]) => {
    const b = document.createElement("button");
    const k = document.createElement("kbd");
    k.textContent = key;
    b.append(k, " " + text);
    b.dataset.label = key;
    b.addEventListener("click", () => setLabel(key));
    labels.appendChild(b);
  });
  const grid = $("grid");
  grid.replaceChildren();
  t.rows.forEach((r, i) => {
    const b = document.createElement("button");
    b.textContent = i + 1;
    b.setAttribute("aria-label", "Row " + (i + 1));
    b.addEventListener("click", () => show(i));
    grid.appendChild(b);
  });
  drawTabs();
  if (!empty) {
    const first = t.rows.findIndex((r, i) => !answer(t, i).label);
    show(first >= 0 ? first : 0);
  }
}

function refresh() {
  [...$("grid").children].forEach((b, i) => {
    b.classList.toggle("labelled", !!answer(task, i).label);
    b.classList.toggle("current", i === current);
  });
  drawTabs();
}

function show(i) {
  current = Math.max(0, Math.min(task.rows.length - 1, i));
  const row = task.rows[current];
  $("question").textContent = task.question;
  const meta = $("meta");
  meta.replaceChildren();
  const add = (name, node) => { const s = document.createElement("span"); s.textContent = name;
                                const b = document.createElement("b"); b.append(node); meta.append(s, b); };
  add("Row", (current + 1) + " of " + task.rows.length);
  task.show.forEach((c) => add(c, row[c] || ""));
  task.links.forEach((c) => {
    const url = row[c] || "";
    const a = document.createElement("a");
    if (url.startsWith("https://review.opendev.org/")) {
      a.href = url; a.target = "_blank"; a.rel = "noopener noreferrer"; a.textContent = url;
    } else a.textContent = "(no link)";
    add(c, a);
  });
  $("text").hidden = !task.text;
  if (task.text) $("text").textContent = row[task.text];
  const a = answer(task, current);
  document.querySelectorAll("#labels button").forEach((b) =>
    b.setAttribute("aria-pressed", String(b.dataset.label === a.label)));
  $("note").value = a.note;
  status("", "");
  refresh();
}

function status(text, kind) { $("saved").textContent = text; $("saved").className = "status " + kind; }

async function store(t, i, label, note) {
  const id = rowId(t, i);
  answers(t)[id] = { label: label, note: note };
  try {
    const r = await fetch("/save", { method: "POST",
      headers: { "Content-Type": "application/json", "X-Hand-Check": "1" },
      body: JSON.stringify({ task: t.key, id: id, label: label, note: note }) });
    if (!r.ok) throw new Error(r.status);
    status("Saved to hand_checks.json", "ok");
  } catch (e) {
    status("NOT saved: is the server still running? (" + e.message + ")", "warn");
  }
  refresh();
}

function setLabel(label) {
  const i = current;
  store(task, i, label, $("note").value);
  if (i + 1 < task.rows.length) show(i + 1);
}

$("note").addEventListener("input", () => {
  clearTimeout(noteTimer);
  const t = task, i = current, note = $("note").value;
  noteTimer = setTimeout(() => store(t, i, answer(t, i).label, note), 500);
});
$("prev").addEventListener("click", () => show(current - 1));
$("next").addEventListener("click", () => show(current + 1));
$("next-open").addEventListener("click", () => {
  for (let k = 1; k <= task.rows.length; k++) {
    const i = (current + k) % task.rows.length;
    if (!answer(task, i).label) { show(i); return; }
  }
  status("Every row in this tab is labelled.", "ok");
});
document.addEventListener("keydown", (e) => {
  if (e.target === $("note") || e.metaKey || e.ctrlKey || e.altKey || !task.rows.length) return;
  const k = e.key === "?" ? "?" : e.key.toUpperCase();
  if (task.labels.some((l) => l[0] === k)) { e.preventDefault(); setLabel(k); }
  else if (e.key === "ArrowLeft") show(current - 1);
  else if (e.key === "ArrowRight") show(current + 1);
});

openTask(DATA.tasks.find((t) => t.rows.length && doneCount(t) < t.rows.length) || DATA.tasks[0]);
</script>
</body>
</html>
"""


def main():
    server = ThreadingHTTPServer(("127.0.0.1", PORT), Handler)
    print(f"Open http://127.0.0.1:{PORT} in your browser. Labels are saved to {SAVED}. "
          "Ctrl+C stops the server.", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
