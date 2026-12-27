/**
 * @file Counts during an operation and the progress table of the target apps.
 */
"use strict";

const planRows = new Map();   // package -> progress bar and state in its row

/**
 * Rebuild the table of target apps. Hidden if the array is empty.
 * @param {Array<{package: string, name: string, version: string, state: string}>} items
 */
function showPlan(items) {
  const body = $("plan").tBodies[0];
  body.replaceChildren();
  planRows.clear();
  for (const item of items) {
    const row = body.insertRow();
    cell(row, item.name);
    cell(row, item.version);
    const bar = document.createElement("progress");
    bar.max = 100;
    bar.value = 0;
    const text = document.createElement("span");
    text.textContent = item.state;
    cell(row, bar).append(text);
    if (item.package) planRows.set(item.package, {bar, text, finished: false});
    else bar.hidden = true;
  }
  $("plan").hidden = !items.length;
  if (items.length) $("progress").hidden = false;
}

const BADGES = {"Done.": ["Done", "done"], "Skip": ["Skip", "skip"], "Failed": ["Failed", "failed"]};

/**
 * Show the state of one row.
 * Done / Skip / Failed are colored badges; states in progress are plain text
 * @param {{text: HTMLSpanElement, finished: boolean}} row
 * @param {string} state
 * @param {number} percent
 */
function setState(row, state, percent) {
  const [label, kind] = BADGES[state] || [state, ""];
  // removal has no percentage, so no number is shown
  const number = !kind && state !== "Removing" && percent && percent < 100;
  row.text.textContent = number ? `${label} ${percent}%` : label;
  row.text.className = kind ? "badge " + kind : "";
  row.finished = Boolean(kind);
}

/**
 * Apply progress to the row of the app and keep that row visible.
 * @param {Progress} p
 */
function updatePlan(p) {
  const row = planRows.get(p.package);
  if (!row) return;
  row.bar.value = p.percent;
  setState(row, p.state, p.percent);
  // scroll only inside the table so the current row is visible
  const tr = row.bar.closest("tr"), box = $("plan-box");
  for (const other of $("plan").tBodies[0].rows) other.classList.toggle("current", other === tr && !row.finished);
  box.scrollTop = tr.offsetTop - box.clientHeight / 2;
}

/**
 * Mark unfinished rows as Not finished.
 * Rows skipped by a failure or disconnect are not left waiting
 */
function closePlan() {
  for (const row of planRows.values()) if (!row.finished) row.text.textContent = "Not finished";
}

/**
 * Show the counts and bar of the whole operation.
 * The overall status shared by install, update and remove
 * @param {Progress} p
 */
function showSummary(p) {
  $("progress").hidden = false;
  $("counts").hidden = false;
  $("count").textContent = `${p.action} ${p.count}/${p.total}`;
  $("finished").textContent = `${p.finished} Finished`;
  $("failed").textContent = `${p.failed} Failed`;
  $("skipped").textContent = `${p.skipped} Skipped`;
  $("bar").value = p.total ? 100 * p.count / p.total : 0;
}
