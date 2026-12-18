#!/usr/bin/env python3
"""Build an offline labelling page for each hand-check task whose CSV exists.

    python3 scripts/make_label_pages.py

Open a page in a browser. Answers are saved in the browser as you go; "Export CSV" downloads
the rows with your_label and note filled in, named as in `export` below. Put that file
next to the page in data/november/.
"""
import csv
import json
from pathlib import Path

DATA = Path("data/november")

# One entry per task. "show" lists the columns printed above the text.
TASKS = [
    {
        "csv": "ai_m3_candidates.csv",
        "page": "ai_m3.html",
        "export": "ai_m3_labels.csv",
        "title": "AI self-declared comments (M3)",
        "question": "Does the comment say that it was written by an AI tool?",
        "id": "id",
        "show": ["author", "kind", "file", "date"],
        "text": "text",
        "links": ["url"],
        "labels": [
            ["Y", "Yes: says this comment was written by an AI tool"],
            ["U", "Used AI for help (testing, checking), but the person wrote the comment"],
            ["N", "No: AI is mentioned for another reason (asking, policy, joke)"],
            ["?", "Can't tell"],
        ],
    },
    {
        "csv": "bot_accounts.csv",
        "page": "bot_accounts.html",
        "export": "bot_accounts_labels.csv",
        "title": "Bot accounts",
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
        "csv": "h3b_sample_50.csv",
        "page": "h3b_sample_50.html",
        "export": "h3b_sample_50_labels.csv",
        "title": "H3b commit messages",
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
        "csv": "variables_check_5.csv",
        "page": "variables_check_5.html",
        "export": "variables_check_5_labels.csv",
        "title": "Variables per change",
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
        "csv": "h4_check_5.csv",
        "page": "h4_check_5.html",
        "export": "h4_check_5_labels.csv",
        "title": "H4 core files",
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
]

TEMPLATE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>__TITLE__</title>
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
           border-bottom: 1px solid var(--line); padding: 10px 20px; }
  .bar { display: flex; gap: 12px; align-items: center; flex-wrap: wrap; max-width: 1200px; margin: 0 auto; }
  h1 { font-size: 17px; margin: 0; }
  .progress { flex: 1; min-width: 120px; height: 6px; background: var(--line); border-radius: 4px; overflow: hidden; }
  .progress div { height: 100%; width: 0; background: var(--done); }
  main { display: grid; grid-template-columns: minmax(0, 1fr) 300px; gap: 16px;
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
  button.primary { background: var(--accent); color: #fff; border-color: var(--accent); }
  .nav { display: flex; gap: 8px; align-items: center; margin-top: 10px; }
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
  .status.warn { color: var(--warn); }
  kbd { font: 12px ui-monospace, Menlo, monospace; border: 1px solid var(--line); border-radius: 4px; padding: 0 4px; }
</style>
</head>
<body>
<header>
  <div class="bar">
    <h1 id="title"></h1>
    <span id="count" class="status"></span>
    <div class="progress" aria-hidden="true"><div id="progress"></div></div>
    <button class="plain" id="next-open">Next unlabelled</button>
    <button class="plain primary" id="export">Export CSV</button>
  </div>
</header>
<main>
  <section class="card" aria-live="polite">
    <p class="question" id="question"></p>
    <div class="meta" id="meta"></div>
    <div class="text" id="text"></div>
    <div class="labels" id="labels" role="group" aria-label="Label"></div>
    <label for="note" class="status">Note</label>
    <textarea id="note"></textarea>
    <div class="nav">
      <button class="plain" id="prev">← Previous</button>
      <button class="plain" id="next">Next →</button>
      <span id="saved" class="status"></span>
    </div>
  </section>
  <aside class="card">
    <h2>How to use</h2>
    <p>Press a label's key, or click it; the page moves to the next row. <kbd>←</kbd> <kbd>→</kbd>
       move without labelling. Answers are saved in this browser. When done, press Export CSV
       and put the file in <code>data/november/</code>.</p>
    <h2>All rows</h2>
    <div class="grid" id="grid"></div>
  </aside>
</main>
<script>
const TASK = __TASK__;
const ROWS = __ROWS__;
const STORE = "opendev-label-" + TASK.page + "-" + ROWS.length;
const KEYS = TASK.labels.map((l) => l[0]);
let answers = {};
try { answers = JSON.parse(localStorage.getItem(STORE) || "{}"); } catch (e) { answers = {}; }
let current = 0;
const $ = (id) => document.getElementById(id);

// Every value from the data is set as text, never as HTML.
document.title = TASK.title;
$("title").textContent = TASK.title;
$("question").textContent = TASK.question;
TASK.labels.forEach(([key, text]) => {
  const b = document.createElement("button");
  const k = document.createElement("kbd");
  k.textContent = key;
  b.append(k, " " + text);
  b.dataset.label = key;
  b.addEventListener("click", () => setLabel(key));
  $("labels").appendChild(b);
});
if (!TASK.text) $("text").hidden = true;
ROWS.forEach((row, i) => {
  const b = document.createElement("button");
  b.textContent = i + 1;
  b.setAttribute("aria-label", "Row " + (i + 1));
  b.addEventListener("click", () => show(i));
  $("grid").appendChild(b);
});

function key(i) { return String(ROWS[i][TASK.id]); }
function answer(i) { return answers[key(i)] || { label: "", note: "" }; }
function save() {
  try { localStorage.setItem(STORE, JSON.stringify(answers)); $("saved").textContent = "Saved"; }
  catch (e) { $("saved").textContent = "Not saved in browser: export the CSV now"; $("saved").className = "status warn"; }
}

function refresh() {
  const done = ROWS.filter((r, i) => answer(i).label).length;
  $("count").textContent = done + " of " + ROWS.length + " labelled";
  $("progress").style.width = (100 * done / ROWS.length) + "%";
  [...$("grid").children].forEach((b, i) => {
    b.classList.toggle("labelled", !!answer(i).label);
    b.classList.toggle("current", i === current);
  });
}

function show(i) {
  current = Math.max(0, Math.min(ROWS.length - 1, i));
  const row = ROWS[current];
  const meta = $("meta");
  meta.replaceChildren();
  const add = (name, node) => { const s = document.createElement("span"); s.textContent = name;
                                const b = document.createElement("b"); b.append(node); meta.append(s, b); };
  add("Row", (current + 1) + " of " + ROWS.length);
  TASK.show.forEach((c) => add(c, row[c] || ""));
  TASK.links.forEach((c) => {
    const url = row[c] || "";
    const a = document.createElement("a");
    if (url.startsWith("https://review.opendev.org/")) {
      a.href = url; a.target = "_blank"; a.rel = "noopener noreferrer"; a.textContent = url;
    } else a.textContent = "(no link)";
    add(c, a);
  });
  if (TASK.text) $("text").textContent = row[TASK.text];
  const a = answer(current);
  document.querySelectorAll("#labels button").forEach((b) =>
    b.setAttribute("aria-pressed", String(b.dataset.label === a.label)));
  $("note").value = a.note;
  $("saved").textContent = "";
  $("saved").className = "status";
  refresh();
}

function setLabel(label) {
  answers[key(current)] = { label: label, note: $("note").value };
  save();
  show(current + 1 < ROWS.length ? current + 1 : current);
}

$("note").addEventListener("input", () => {
  answers[key(current)] = { label: answer(current).label, note: $("note").value };
  save();
});
$("prev").addEventListener("click", () => show(current - 1));
$("next").addEventListener("click", () => show(current + 1));
$("next-open").addEventListener("click", () => {
  for (let k = 1; k <= ROWS.length; k++) {
    const i = (current + k) % ROWS.length;
    if (!answer(i).label) { show(i); return; }
  }
  $("saved").textContent = "All rows are labelled.";
});
document.addEventListener("keydown", (e) => {
  if (e.target === $("note") || e.metaKey || e.ctrlKey || e.altKey) return;
  const k = e.key === "?" ? "?" : e.key.toUpperCase();
  if (KEYS.includes(k)) { e.preventDefault(); setLabel(k); }
  else if (e.key === "ArrowLeft") show(current - 1);
  else if (e.key === "ArrowRight") show(current + 1);
});

function csvCell(value) {
  let text = String(value == null ? "" : value);
  // A spreadsheet would run a cell starting with these as a formula. Only the id and
  // label columns are read back, so the quote changes nothing in the analysis.
  if (/^[=+\-@\t\r]/.test(text)) text = "'" + text;
  return /[",\n\r]/.test(text) ? '"' + text.replace(/"/g, '""') + '"' : text;
}
$("export").addEventListener("click", () => {
  const columns = Object.keys(ROWS[0]).filter((c) => c !== "your_label" && c !== "note")
    .concat(["your_label", "note"]);
  const lines = [columns.join(",")];
  ROWS.forEach((row, i) => {
    const out = Object.assign({}, row, { your_label: answer(i).label, note: answer(i).note });
    lines.push(columns.map((c) => csvCell(out[c])).join(","));
  });
  const blob = new Blob([lines.join("\r\n") + "\r\n"], { type: "text/csv;charset=utf-8" });
  const link = document.createElement("a");
  link.href = URL.createObjectURL(blob);
  link.download = TASK.export;
  link.click();
  setTimeout(() => URL.revokeObjectURL(link.href), 1000);
});

const first = ROWS.findIndex((r, i) => !answer(i).label);
show(first >= 0 ? first : 0);
</script>
</body>
</html>
"""


def safe_json(value):
    # Escape "<" so that no text can close the script element.
    return json.dumps(value, ensure_ascii=False).replace("<", "\\u003c")


def main():
    for task in TASKS:
        source = DATA / task["csv"]
        if not source.exists():
            continue
        with source.open(newline="", encoding="utf-8") as handle:
            rows = list(csv.DictReader(handle))
        page = TEMPLATE.replace("__TITLE__", task["title"])
        page = page.replace("__TASK__", safe_json(task)).replace("__ROWS__", safe_json(rows))
        (DATA / task["page"]).write_text(page, encoding="utf-8")
        print(f"{DATA / task['page']}: {len(rows)} rows")


if __name__ == "__main__":
    main()
