"""Remove. An app is left alone if removing it would also remove other packages."""
import os

from . import ssh
from .progress import Progress
from .scripts import remove_script
from .tasks import left, run_to_end


def remove(host, apps, installed, tmp, total):
    """Remove one app at a time. Apps that are not installed are skipped.

    Args:
        host: user@host.
        apps: apps requested for removal.
        installed: installed packages and versions.
        tmp: local working folder.
        total: number of requested items.

    Returns:
        1 if anything failed, otherwise 0.
    """
    progress, done, failed = Progress("Remove", total, total - len(apps)), set(), {}
    attempted = set()
    for a in apps:
        if a["package"] not in installed:
            progress.start(a)
            done.add(a["package"])
            progress.end("Skip")

    def run(resumed):
        """One pass. Called again after a disconnect."""
        pending = left(apps, done, failed)
        if not pending:
            return
        remote_dir = ssh.make_temp_dir(host)
        try:
            script = os.path.join(tmp, "remove.sh")
            with open(script, "w", encoding="utf-8") as f:
                f.write(remove_script(pending, remote_dir))
            if not ssh.copy(host, [script], remote_dir):
                raise RuntimeError("Could not copy the script to the device")
            progress.redraw_below()
            _follow_remove(ssh.Remote(host, ssh.sudo_command(remote_dir, "remove.sh")),
                           pending, progress, done, failed, attempted)
        finally:
            ssh.remove_temp_dir(host, remote_dir)

    return run_to_end(host, apps, progress, done, failed, run)


def _follow_remove(remote, apps, progress, done, failed, attempted):
    """Turn the @@start and @@done lines of the remove script into progress."""
    by_package = {a["package"]: a for a in apps}
    log, started = [], False
    while True:
        line = remote.line()
        if line is None:
            break
        words = line.split()
        if words[:1] == ["@@start"]:
            log, started = [], True
            attempted_now = words[1] in attempted
            attempted.add(words[1])
            progress.start(by_package[words[1]])
            progress.show("Removing", 50)
        elif words[:1] == ["@@done"]:
            app, result = by_package[words[1]], words[2]
            if result == "fail":
                failed[app["package"]] = (app["title"], log)
                progress.end("Failed")
            else:
                done.add(app["package"])
                # even on skip, an app whose removal had started before a disconnect counts as removed
                removed = result == "ok" or attempted_now
                progress.end("Done." if removed else "Skip")
            log = []
        elif line.strip():
            if not started:
                print(line, end="\r\n")  # preparation messages before the first removal
            log.append(line)
    remote.wait()
    if any(a["package"] not in done and a["package"] not in failed for a in apps):
        raise RuntimeError("\n  ".join(["The script on the device stopped early", *log]))
