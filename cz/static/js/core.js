/**
 * @file State shared by the whole page and common helpers. Loaded first.
 */
"use strict";

/** @typedef {{host: string, user: string, password: string}} Session */
/** @typedef {{code: string, name: string, package: string, installed: string, latest: string, update: boolean, about: string}} App */
/**
 * @typedef {{action: string, count: number, total: number, finished: number, failed: number, skipped: number,
 *            name: string, package: string, state: string, percent: number}} Progress
 */
/** @typedef {{ok: boolean, apps: (App[]|undefined), catalog: (App[]|undefined), hint: (string|undefined), progress: (boolean|undefined)}} Result */

const $ = id => document.getElementById(id);
const tabs = [...document.querySelectorAll("#tabs button")];
let session = null;   // host / user / password that connected; gone when the page is closed
let apps = [];       // store apps on the device
let catalog = [];    // every store app (the Install list)

/**
 * Show the message below the connection form.
 * @param {string} text
 * @param {boolean} [error] show in red
 */
function setStatus(text, error = false) {
  $("status").textContent = text;
  $("status").classList.toggle("error", error);
}

/**
 * Switch tabs. No panel is shown before connecting.
 * @param {"list"|"install"|"update"|"remove"} name
 */
function selectTab(name) {
  for (const t of tabs) {
    const on = t.dataset.tab === name;
    t.setAttribute("aria-selected", on);
    $("panel-" + t.dataset.tab).hidden = !on || !session;
  }
}

/**
 * Disable buttons and tabs during a task, except buttons with class="always".
 * @param {boolean} busy
 */
function setBusy(busy) {
  for (const b of document.querySelectorAll("button:not(dialog button, .always)")) b.disabled = busy;
  for (const t of tabs) t.disabled = busy || !session;
}
