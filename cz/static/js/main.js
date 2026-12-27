/**
 * @file Flow of connecting and of each operation, and button handlers. Loaded last.
 */
"use strict";

for (const id of ["host", "user"]) $(id).value = localStorage.getItem("cz-" + id) || "";

/**
 * Read the installed apps again and show them.
 * @returns {Promise<Result>}
 */
async function refresh() {
  const result = await run("list", "", session);
  if (result.apps) { apps = result.apps; catalog = result.catalog || []; render(); }
  return result;
}

/**
 * Connect, show the list and start checking the status.
 * @param {SubmitEvent} event
 */
async function connect(event) {
  event.preventDefault();
  const who = {host: $("host").value.trim(), user: $("user").value.trim(), password: $("password").value};
  disconnect();
  setBusy(true);
  setStatus("Connecting…");
  $("log").textContent = "";
  const result = await run("list", "", who);
  if (result.ok && result.apps) {
    session = who;
    apps = result.apps;
    catalog = result.catalog || [];
    for (const id of ["host", "user"]) localStorage.setItem("cz-" + id, who[id]);
    render();
    setStatus(`Connected to ${who.user}@${who.host}. ${apps.length} apps found.`);
    selectTab("list");
    poll(who);
  } else {
    setStatus(result.hint || "Could not connect. Check host, user and password.", true);
    $("terminal").open = true;
  }
  setBusy(false);
}

/**
 * Forget the connection and clear the display.
 */
function disconnect() {
  stopPolling();
  session = null;
  apps = [];
  catalog = [];
  render();
  $("progress").hidden = true;
  showPlan([]);
  selectTab("list");
  for (const t of tabs) t.disabled = true;
}

/**
 * Run install, update or remove and show the result.
 * @param {"install"|"update"|"remove"} command
 * @param {string} targets one per line
 */
async function task(command, targets) {
  setBusy(true);
  $("log").textContent = "";
  showPlan([]);
  // show the status box at the top as soon as the button is pressed
  $("progress").hidden = false;
  $("counts").hidden = true;
  $("bar").hidden = false;
  $("bar").value = 0;
  const action = command[0].toUpperCase() + command.slice(1);
  $("count").textContent = action + ": preparing…";
  setStatus("Working…");
  $("status").scrollIntoView({behavior: "smooth"});
  const result = await run(command, targets, session);
  closePlan();
  await refresh();
  let message = result.ok ? "Finished." : result.hint || "Some tasks failed. See terminal output.";
  if (!result.progress) {
    // nothing to do, or it failed before starting: do not leave "preparing…" on screen
    const nothing = command === "update" ? "No updates." : "Nothing to do.";
    if (result.ok) message = nothing;
    $("bar").hidden = true;
    $("count").textContent = result.ok ? nothing : action + " could not start.";
  }
  setStatus(message, !result.ok);
  if (!result.ok) $("terminal").open = true;
  setBusy(false);
}

const selected = name => [...$("table-" + name).querySelectorAll("tbody input:checked")];
const codes = boxes => boxes.map(b => b.value).join("\n");

$("connect").onsubmit = connect;
for (const id of ["host", "user", "password"]) {
  $(id).oninput = () => {
    if (session) { disconnect(); setStatus("Settings changed. Press Connect again."); }
  };
}
for (const t of tabs) t.onclick = () => selectTab(t.dataset.tab);
$("refresh").onclick = async () => {
  setBusy(true);
  setStatus("Loading…");
  const result = await refresh();
  setStatus(result.ok ? "List updated." : result.hint || "Could not load the list.", !result.ok);
  setBusy(false);
};
$("install-selected").onclick = () => {
  const boxes = selected("install");
  if (!boxes.length) return setStatus("Select at least one app.", true);
  task("install", codes(boxes));
};
$("update-all").onclick = () => task("update", "");
$("update-selected").onclick = () => {
  const boxes = selected("update");
  if (!boxes.length) return setStatus("Select at least one app.", true);
  task("update", codes(boxes));
};
$("remove-selected").onclick = () => {
  const boxes = selected("remove");
  if (!boxes.length) return setStatus("Select at least one app.", true);
  $("confirm-list").replaceChildren(...boxes.map(b => {
    const li = document.createElement("li");
    li.textContent = `${b.dataset.name} (${b.value})`;
    return li;
  }));
  const dialog = $("confirm");
  dialog.returnValue = "cancel";
  dialog.onclose = () => { if (dialog.returnValue === "remove") task("remove", codes(boxes)); };
  dialog.showModal();
};
$("copy-log").onclick = async () => {
  const text = $("log").textContent;
  if (!text) { $("copy-info").textContent = "Nothing to copy."; return; }
  try {
    await navigator.clipboard.writeText(text);
    $("copy-info").textContent = "Copied.";
  } catch (e) {
    // if copying is not allowed, select everything so it can be copied by hand
    getSelection().selectAllChildren($("log"));
    $("copy-info").textContent = "Could not copy. The text is selected, so copy it manually.";
  }
  setTimeout(() => { $("copy-info").textContent = ""; }, 4000);
};
for (const all of document.querySelectorAll(".select-all")) {
  all.onchange = () => {
    for (const box of visibleBoxes(all.closest("table"))) box.checked = all.checked;
  };
}
document.addEventListener("change", e => {
  const table = e.target.closest("tbody input") && e.target.closest("table");
  if (table) applySearch(table.id.slice("table-".length));
});
