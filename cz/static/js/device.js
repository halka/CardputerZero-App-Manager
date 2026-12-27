/**
 * @file Periodic check of the device and link status.
 */
"use strict";

// while connected, check the device and link every 5 seconds
const INTERVAL = 5000;
const INFO = {latency: "Response", battery: "Battery", temp: "CPU temp", disk: "Disk",
              memory: "Memory", wifi: "Wi-Fi", uptime: "Uptime"};
let timer = null;

/**
 * Show the device status.
 * @param {Object<string, string>|null} info Offline if null
 */
function showDevice(info) {
  $("device").hidden = false;
  $("device").classList.toggle("offline", !info);
  $("link").textContent = info ? "Online" : "Offline";
  $("checked").textContent = "checked " + new Date().toLocaleTimeString();
  if (!info) return;   // keep the last values, dimmed
  $("info").replaceChildren(...Object.entries(INFO).map(([key, label]) => {
    const item = document.createElement("div");
    const term = document.createElement("dt");
    const value = document.createElement("dd");
    term.textContent = label;
    value.textContent = info[key];
    item.append(term, value);
    return item;
  }));
}

/**
 * Check the status once and schedule the next check.
 * The output is kept out of the terminal box; only the status line is read
 * @param {Session} who the connection to check; stops when it changes
 */
async function poll(who) {
  const start = Date.now();
  let info = null;
  try {
    const res = await fetch("/run", {
      method: "POST",
      headers: {"Content-Type": "application/json"},
      body: JSON.stringify({command: "status", targets: "", ...who})
    });
    if (res.status === 409) info = undefined;   // another page is checking
    else {
      const line = (await res.text()).split("\n").find(l => l.startsWith("@@device "));
      if (line) info = JSON.parse(line.slice(9));
    }
  } catch (e) { /* also Offline when the server cannot be reached */ }
  if (session !== who) return;   // drop old results after disconnecting or reconnecting
  if (info !== undefined) showDevice(info);
  timer = setTimeout(() => poll(who), Math.max(0, INTERVAL - (Date.now() - start)));
}

/**
 * Stop the periodic check and hide the display.
 */
function stopPolling() {
  clearTimeout(timer);
  $("device").hidden = true;
  $("info").replaceChildren();
}
