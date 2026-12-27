/**
 * @file The list tables of List, Install, Update and Remove.
 */
"use strict";

/**
 * Add a cell to a row.
 * @param {HTMLTableRowElement} row
 * @param {string|Node} content
 * @returns {HTMLTableCellElement}
 */
function cell(row, content) {
  const td = row.insertCell();
  td.append(content);
  return td;
}

/**
 * Link to the store page.
 * @param {App} app
 * @returns {HTMLAnchorElement}
 */
function appLink(app) {
  const a = document.createElement("a");
  a.href = "https://cardputer.cc/#/apps/" + encodeURIComponent(app.code);
  a.target = "_blank";
  a.rel = "noopener noreferrer";
  a.textContent = app.code;
  return a;
}

/**
 * Checkbox selecting a row. Its value is the share code.
 * @param {App} app
 * @returns {HTMLInputElement}
 */
function checkbox(app) {
  const box = document.createElement("input");
  box.type = "checkbox";
  box.value = app.code;
  box.dataset.name = app.name;
  box.setAttribute("aria-label", "Select " + app.name);
  return box;
}

/**
 * Replace the contents of a table.
 * @param {string} name the name in table-<name>
 * @param {App[]} rows
 * @param {Array<function(App): (string|Node)>} columns functions building each column
 * @param {string} emptyText text shown when there are no rows
 */
function fillTable(name, rows, columns, emptyText) {
  const table = $("table-" + name);
  const body = table.tBodies[0];
  body.replaceChildren();
  for (const app of rows) {
    const row = body.insertRow();
    // the search also covers the package name and description that are not on screen
    row.dataset.package = app.package;
    row.dataset.about = app.about || "";
    for (const column of columns) cell(row, column(app));
  }
  if (!rows.length) {
    const td = body.insertRow().insertCell();
    td.colSpan = table.tHead.rows[0].cells.length;
    td.className = "empty";
    td.textContent = emptyText;
  }
  applySearch(name);   // keep the current search after reloading
}

/**
 * Badge showing whether there is an update.
 * @param {App} app
 * @returns {HTMLSpanElement}
 */
function badge(app) {
  const s = document.createElement("span");
  s.className = "badge" + (app.update ? " update" : "");
  s.textContent = app.update ? "Update available" : "Up to date";
  return s;
}

/**
 * Name cell of the store list, with a short description below.
 * @param {App} app
 * @returns {HTMLDivElement}
 */
function nameAndSummary(app) {
  const div = document.createElement("div"), summary = document.createElement("small");
  summary.textContent = app.summary;
  div.append(app.name, summary);
  return div;
}

/**
 * Status cell of the store list. Empty if not installed.
 * @param {App} app
 * @returns {string|HTMLSpanElement}
 */
function storeStatus(app) {
  if (!app.installed) return "";
  const s = badge(app);
  if (!app.update) s.textContent = "Installed";
  return s;
}

/**
 * Apply apps and catalog to the list tables.
 */
function render() {
  const name = a => a.name, installed = a => a.installed, latest = a => a.latest;
  fillTable("list", apps, [name, appLink, installed, latest, badge], "No store apps on this device.");
  fillTable("update", apps.filter(a => a.update), [checkbox, name, appLink, installed, latest], "Everything is up to date.");
  fillTable("remove", apps, [checkbox, name, appLink, installed], "No apps to remove.");
  fillTable("install", catalog, [checkbox, nameAndSummary, appLink, latest, storeStatus], "The store has no apps.");
}
