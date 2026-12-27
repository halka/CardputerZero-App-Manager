/**
 * @file Requests to the local server and parsing of its output (lines starting with @@).
 */
"use strict";

/**
 * Parse one line of server output.
 * Progress and lists are applied to the page while the output is read
 * @param {string} line
 * @param {Result} result receives what was parsed
 */
function handle(line, result) {
  if (line.startsWith("@@progress ")) {
    const p = JSON.parse(line.slice(11));
    result.progress = true;
    showSummary(p);
    updatePlan(p);
    // removed apps (and ones that were not installed) leave the lists without waiting for the end
    if (p.action === "Remove" && (p.state === "Done." || p.state === "Skip")) {
      apps = apps.filter(a => a.package !== p.package);
      render();
    }
    return;
  }
  if (line.startsWith("@@plan ")) {
    const items = JSON.parse(line.slice(7));
    showPlan(items);
    const found = items.filter(i => i.package).length;
    setStatus(`Found ${found} ${found === 1 ? "app" : "apps"}.`);
    return;
  }
  if (line.startsWith("@@apps ")) { result.apps = JSON.parse(line.slice(7)); return; }
  if (line.startsWith("@@catalog ")) { result.catalog = JSON.parse(line.slice(10)); return; }
  if (line.startsWith("@@exit ")) { result.ok = line.slice(7) === "0"; return; }
  if (line.startsWith("@@status ")) {
    line = line.slice(9);
    if (/^Reconnected/.test(line)) setStatus("Reconnected. Resuming…");
    else if (/^Connection lost/.test(line)) setStatus("Connection lost. Reconnecting…", true);
    else if (line.startsWith("Run `ssh")) result.hint = line;
    else if (/^(Analyzing|Checking|Preparing)/.test(line)) setStatus(line);
  }
  $("log").textContent += line + "\n";
  $("log").scrollTop = $("log").scrollHeight;
}

/**
 * Run an operation on the server and wait until all output is read.
 * @param {"install"|"list"|"update"|"remove"} command
 * @param {string} targets one per line
 * @param {Session} who
 * @returns {Promise<Result>}
 */
async function run(command, targets, who) {
  const result = {ok: false};
  try {
    const res = await fetch("/run", {
      method: "POST",
      headers: {"Content-Type": "application/json"},
      body: JSON.stringify({command, targets, ...who})
    });
    if (!res.ok) { result.hint = await res.text(); return result; }
    const reader = res.body.pipeThrough(new TextDecoderStream()).getReader();
    let rest = "";
    for (;;) {
      const {value, done} = await reader.read();
      if (done) break;
      const lines = (rest + value).split("\n");
      rest = lines.pop();
      lines.forEach(line => handle(line, result));
    }
    if (rest) handle(rest, result);
  } catch (e) {
    result.hint = "Cannot reach the local server. Is it still running?";
  }
  return result;
}
