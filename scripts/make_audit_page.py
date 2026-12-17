#!/usr/bin/env python3
"""Build an offline HTML page for labelling the audit comments.

Reads data/november/audit_200.csv and writes data/november/audit_200.html. Open the page
in a browser: answers are saved in the browser as you go, and "Export CSV" downloads them
as audit_200_labels.csv, with the same columns as the audit file.
"""
import csv
import json
from pathlib import Path

AUDIT = Path("data/november/audit_200.csv")
PAGE = Path("data/november/audit_200.html")

TEMPLATE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Comment audit</title>
<style>
  :root {
    color-scheme: light;
    --bg: #f6f6f4; --card: #ffffff; --ink: #191919; --muted: #666666; --line: #dcdcd8;
    --accent: #257de0; --accent-ink: #ffffff; --done: #1f7a35; --warn: #b54708;
    --code: #f0f0ec;
  }
  @media (prefers-color-scheme: dark) {
    :root {
      color-scheme: dark;
      --bg: #141414; --card: #1e1e1e; --ink: #efefef; --muted: #a0a0a0; --line: #3a3a3a;
      --accent: #338ced; --accent-ink: #ffffff; --done: #4cc46a; --warn: #f0a050;
      --code: #262626;
    }
  }
  * { box-sizing: border-box; }
  body { margin: 0; background: var(--bg); color: var(--ink);
         font: 15px/1.5 -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif; }
  header { position: sticky; top: 0; z-index: 2; background: var(--bg);
           border-bottom: 1px solid var(--line); padding: 10px 20px; }
  .bar { display: flex; gap: 12px; align-items: center; flex-wrap: wrap; }
  h1 { font-size: 17px; margin: 0 12px 0 0; }
  .progress { flex: 1; min-width: 160px; height: 8px; background: var(--line);
              border-radius: 4px; overflow: hidden; }
  .progress div { height: 100%; background: var(--done); width: 0; }
  main { display: grid; grid-template-columns: minmax(0, 1fr) 300px; gap: 20px;
         max-width: 1200px; margin: 0 auto; padding: 20px; }
  @media (max-width: 860px) { main { grid-template-columns: 1fr; } }
  .card { background: var(--card); border: 1px solid var(--line); border-radius: 10px;
          padding: 18px 20px; }
  .meta { display: grid; grid-template-columns: max-content 1fr; gap: 4px 14px;
          color: var(--muted); font-size: 14px; margin-bottom: 14px; }
  .meta b { color: var(--ink); font-weight: 600; word-break: break-all; }
  .text { background: var(--code); border-radius: 8px; padding: 12px 14px;
          white-space: pre-wrap; word-wrap: break-word; max-height: 46vh; overflow: auto;
          font: 14px/1.5 ui-monospace, SFMono-Regular, Menlo, monospace; }
  .labels { display: grid; grid-template-columns: repeat(5, 1fr); gap: 8px; margin: 16px 0 10px; }
  .labels button { padding: 10px 6px; border: 1px solid var(--line); border-radius: 8px;
                   background: var(--card); color: var(--ink); cursor: pointer; font-size: 14px;
                   text-align: left; line-height: 1.3; }
  .labels button kbd { font-weight: 700; }
  .labels button[aria-pressed="true"] { background: var(--accent); color: var(--accent-ink);
                                         border-color: var(--accent); }
  textarea { width: 100%; min-height: 54px; border: 1px solid var(--line); border-radius: 8px;
             padding: 8px 10px; background: var(--card); color: var(--ink); font: inherit; }
  .nav { display: flex; gap: 8px; margin-top: 12px; flex-wrap: wrap; }
  button.plain { padding: 7px 12px; border: 1px solid var(--line); border-radius: 8px;
                 background: var(--card); color: var(--ink); cursor: pointer; font: inherit; }
  button.primary { background: var(--accent); color: var(--accent-ink); border-color: var(--accent); }
  button:focus-visible, textarea:focus-visible, a:focus-visible { outline: 2px solid var(--accent);
                                                                    outline-offset: 2px; }
  a { color: var(--accent); }
  .grid { display: grid; grid-template-columns: repeat(10, 1fr); gap: 4px; margin-top: 10px; }
  .grid button { aspect-ratio: 1; border: 1px solid var(--line); border-radius: 5px;
                 background: var(--card); color: var(--muted); font-size: 11px; cursor: pointer;
                 padding: 0; }
  .grid button.labelled { background: var(--done); border-color: var(--done); color: #fff; }
  .grid button.current { outline: 2px solid var(--accent); outline-offset: 1px; }
  aside h2 { font-size: 14px; margin: 0 0 6px; }
  aside p, aside li { font-size: 13px; color: var(--muted); }
  aside ul { padding-left: 18px; margin: 6px 0; }
  .status { font-size: 13px; color: var(--muted); }
  .status.warn { color: var(--warn); }
  kbd { font: 12px ui-monospace, Menlo, monospace; border: 1px solid var(--line);
        border-radius: 4px; padding: 0 4px; }
</style>
</head>
<body>
<header>
  <div class="bar">
    <h1>Comment audit</h1>
    <span id="count" class="status"></span>
    <div class="progress" aria-hidden="true"><div id="progress"></div></div>
    <button class="plain" id="next-open">Next unlabelled</button>
    <button class="plain primary" id="export">Export CSV</button>
  </div>
</header>
<main>
  <section class="card" aria-live="polite">
    <div class="meta">
      <span>Comment</span><b id="m-id"></b>
      <span>Comment by</span><b id="m-author"></b>
      <span>Change owner</span><b id="m-owner"></b>
      <span>Where</span><b id="m-where"></b>
      <span>Date</span><b id="m-date"></b>
      <span>Link</span><b><a id="m-link" target="_blank" rel="noopener noreferrer">Open on OpenDev</a></b>
    </div>
    <div class="text" id="m-text"></div>
    <div class="labels" role="group" aria-label="Label">
      <button data-label="H"><kbd>H</kbd> Human review</button>
      <button data-label="N"><kbd>N</kbd> Human, not review</button>
      <button data-label="A"><kbd>A</kbd> Change author</button>
      <button data-label="B"><kbd>B</kbd> Bot</button>
      <button data-label="?"><kbd>?</kbd> Can't tell</button>
    </div>
    <label for="note" class="status">Note (write AI if the text says an AI tool wrote it)</label>
    <textarea id="note"></textarea>
    <div class="nav">
      <button class="plain" id="prev">← Previous</button>
      <button class="plain" id="next">Next →</button>
      <span id="saved" class="status"></span>
    </div>
  </section>
  <aside class="card">
    <h2>Labels</h2>
    <ul>
      <li><b>H</b>: review content, by a person who is not the change's author</li>
      <li><b>N</b>: by a person, but not review content (CI command, thanks, status note)</li>
      <li><b>A</b>: by the change's author: the owner, or whoever uploaded that patch set</li>
      <li><b>B</b>: by a bot or automated account</li>
      <li><b>?</b>: cannot tell</li>
    </ul>
    <p>Keys: <kbd>H</kbd> <kbd>N</kbd> <kbd>A</kbd> <kbd>B</kbd> <kbd>?</kbd> to label,
       <kbd>←</kbd> <kbd>→</kbd> to move. Labelling moves on to the next comment.
       Answers are saved in this browser; export the CSV when done.</p>
    <h2>All comments</h2>
    <div class="grid" id="grid"></div>
  </aside>
</main>
<script>
const ROWS = __ROWS__;
const STORE = "opendev-audit-" + __VERSION__;
const LABELS = ["H", "N", "A", "B", "?"];
let answers = {};
try { answers = JSON.parse(localStorage.getItem(STORE) || "{}"); } catch (e) { answers = {}; }
let current = 0;

const $ = (id) => document.getElementById(id);
const grid = $("grid");
ROWS.forEach((row, i) => {
  const b = document.createElement("button");
  b.textContent = row.audit_id;
  b.setAttribute("aria-label", "Comment " + row.audit_id);
  b.addEventListener("click", () => show(i));
  grid.appendChild(b);
});

function save() {
  try { localStorage.setItem(STORE, JSON.stringify(answers)); $("saved").textContent = "Saved"; }
  catch (e) { $("saved").textContent = "Not saved in browser: export the CSV now"; $("saved").className = "status warn"; }
}

function answer(i) { return answers[ROWS[i].audit_id] || { label: "", note: "" }; }

function refresh() {
  const done = ROWS.filter((r) => (answers[r.audit_id] || {}).label).length;
  $("count").textContent = done + " of " + ROWS.length + " labelled";
  $("progress").style.width = (100 * done / ROWS.length) + "%";
  [...grid.children].forEach((b, i) => {
    b.classList.toggle("labelled", !!answer(i).label);
    b.classList.toggle("current", i === current);
  });
}

function show(i) {
  current = Math.max(0, Math.min(ROWS.length - 1, i));
  const row = ROWS[current];
  // Comment text is untrusted: only ever set as text, never as HTML.
  $("m-id").textContent = row.audit_id + " of " + ROWS.length;
  $("m-author").textContent = row.author;
  const owner = row.change_owner || "";
  const uploader = row.patch_set_uploader || "";
  $("m-owner").textContent = uploader && uploader !== owner
    ? owner + " (patch set uploaded by " + uploader + ")"
    : owner || "(unknown)";
  $("m-where").textContent = row.kind + (row.file ? " · " + row.file : "");
  $("m-date").textContent = row.date;
  const link = $("m-link");
  if (row.url.startsWith("https://review.opendev.org/")) { link.href = row.url; link.textContent = row.url; }
  else { link.removeAttribute("href"); link.textContent = "(no link)"; }
  $("m-text").textContent = row.text;
  const a = answer(current);
  document.querySelectorAll(".labels button").forEach((b) =>
    b.setAttribute("aria-pressed", String(b.dataset.label === a.label)));
  $("note").value = a.note;
  $("saved").textContent = "";
  $("saved").className = "status";
  refresh();
}

function setLabel(label) {
  const id = ROWS[current].audit_id;
  answers[id] = { label: label, note: $("note").value };
  save();
  show(current + 1 < ROWS.length ? current + 1 : current);
}

document.querySelectorAll(".labels button").forEach((b) =>
  b.addEventListener("click", () => setLabel(b.dataset.label)));
$("note").addEventListener("input", () => {
  const id = ROWS[current].audit_id;
  answers[id] = { label: answer(current).label, note: $("note").value };
  save();
});
$("prev").addEventListener("click", () => show(current - 1));
$("next").addEventListener("click", () => show(current + 1));
$("next-open").addEventListener("click", () => {
  const n = ROWS.length;
  for (let k = 1; k <= n; k++) {
    const i = (current + k) % n;
    if (!answer(i).label) { show(i); return; }
  }
  $("saved").textContent = "All comments are labelled.";
});

document.addEventListener("keydown", (e) => {
  if (e.target === $("note") || e.metaKey || e.ctrlKey || e.altKey) return;
  const key = e.key === "?" ? "?" : e.key.toUpperCase();
  if (LABELS.includes(key)) { e.preventDefault(); setLabel(key); }
  else if (e.key === "ArrowLeft") show(current - 1);
  else if (e.key === "ArrowRight") show(current + 1);
});

function csvCell(value) {
  const text = String(value == null ? "" : value);
  return /[",\n\r]/.test(text) ? '"' + text.replace(/"/g, '""') + '"' : text;
}

$("export").addEventListener("click", () => {
  const columns = Object.keys(ROWS[0]);
  const lines = [columns.join(",")];
  ROWS.forEach((row) => {
    const a = answers[row.audit_id] || {};
    const out = Object.assign({}, row, { your_label: a.label || "", note: a.note || "" });
    lines.push(columns.map((c) => csvCell(out[c])).join(","));
  });
  const blob = new Blob([lines.join("\r\n") + "\r\n"], { type: "text/csv;charset=utf-8" });
  const link = document.createElement("a");
  link.href = URL.createObjectURL(blob);
  link.download = "audit_200_labels.csv";
  link.click();
  setTimeout(() => URL.revokeObjectURL(link.href), 1000);
});

show(ROWS.findIndex((r, i) => !answer(i).label) >= 0 ? ROWS.findIndex((r, i) => !answer(i).label) : 0);
</script>
</body>
</html>
"""


def main():
    with AUDIT.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    # Escape "<" so that no comment text can close the script element.
    data = json.dumps(rows, ensure_ascii=False).replace("<", "\\u003c")
    version = json.dumps(f"{len(rows)}-{rows[0]['url'][-20:]}")
    page = TEMPLATE.replace("__ROWS__", data).replace("__VERSION__", version)
    PAGE.write_text(page, encoding="utf-8")
    print(f"Open {PAGE} in a browser to label {len(rows)} comments.")


if __name__ == "__main__":
    main()
