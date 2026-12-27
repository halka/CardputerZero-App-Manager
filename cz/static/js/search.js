/**
 * @file Full-text search of the lists. Rows are only hidden, so checks survive a new search.
 */
"use strict";

/**
 * Ignore the difference between full-width and half-width, upper and lower case.
 * @param {string} text
 * @returns {string}
 */
function normalize(text) {
  return text.normalize("NFKC").toLowerCase();
}

/**
 * Show only rows containing every word. All columns, the package name and the catalog text are searched.
 * @param {string} name the name in table-<name>
 */
function applySearch(name) {
  const table = $("table-" + name), body = table.tBodies[0];
  const words = normalize($("search-" + name).value).split(/\s+/).filter(Boolean);
  const rows = [...body.querySelectorAll("tr[data-package]")];
  let shown = 0, hiddenChecked = 0;
  for (const row of rows) {
    row.searchText ??= normalize([row.dataset.package, row.dataset.about, ...[...row.cells].map(c => c.textContent)].join(" "));
    const text = row.searchText;
    row.hidden = !words.every(w => text.includes(w));
    if (!row.hidden) shown++;
    else if (row.querySelector("input:checked")) hiddenChecked++;
  }

  body.querySelector(".no-match")?.remove();
  if (rows.length && !shown) {
    const row = body.insertRow();
    row.className = "no-match";
    const td = row.insertCell();
    td.colSpan = table.tHead.rows[0].cells.length;
    td.className = "empty";
    td.textContent = "No matching apps.";
  }

  // hidden rows that are checked are still acted on, so report their number
  const info = words.length ? [`${shown} of ${rows.length}`] : [];
  if (hiddenChecked) info.push(`${hiddenChecked} selected ${hiddenChecked === 1 ? "app is" : "apps are"} hidden`);
  $("found-" + name).textContent = info.join(" · ");
  if (name === "install") {
    const n = body.querySelectorAll("input:checked").length;
    $("install-selected").textContent = n ? `Install selected (${n})` : "Install selected";
  }
  syncSelectAll(table);
}

/**
 * Make the header checkbox match the visible rows.
 * @param {HTMLTableElement} table
 */
function syncSelectAll(table) {
  const all = table.querySelector(".select-all");
  if (!all) return;
  const boxes = visibleBoxes(table);
  all.checked = boxes.length > 0 && boxes.every(b => b.checked);
  all.disabled = !boxes.length;
}

/**
 * Checkboxes of the visible rows.
 * @param {HTMLTableElement} table
 * @returns {HTMLInputElement[]}
 */
function visibleBoxes(table) {
  return [...table.querySelectorAll("tbody tr:not([hidden]) input")];
}

for (const name of ["list", "install", "update", "remove"]) $("search-" + name).oninput = () => applySearch(name);
