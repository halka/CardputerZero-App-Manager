"""Install and update: download, send to the device and install one app at a time."""
import os
import subprocess
import time

from . import ssh
from .catalog import sha256_of
from .inventory import installed_versions
from .progress import Progress
from .scripts import install_script
from .tasks import left, run_to_end


def download(app, path, progress):
    """Download while reporting progress from the file size."""
    if os.path.exists(path) and sha256_of(path) == app["sha256"]:
        return True  # already fetched before a reconnect
    proc = subprocess.Popen(["curl", "-fsSL", "--retry", "2", "-o", path, app["url"]],
                            stderr=subprocess.DEVNULL)
    while proc.poll() is None:
        if app["size"] and os.path.exists(path):
            progress.show(percent=30 * os.path.getsize(path) / app["size"])
        time.sleep(0.2)
    return proc.returncode == 0


def _install_pass(host, apps, tmp, progress, done, failed, attempted):
    """Install apps over one connection. Finished ones are recorded in done or failed."""
    remote_dir = ssh.make_temp_dir(host)
    try:
        script = os.path.join(tmp, "install.sh")
        with open(script, "w", encoding="utf-8") as f:
            f.write(install_script(apps, remote_dir))
        if not ssh.copy(host, [script], remote_dir):
            raise RuntimeError("Could not copy the script to the device")

        ssh.status("Preparing the device (updating package lists can take a while)")
        remote = ssh.Remote(host, ssh.sudo_command(remote_dir, "install.sh"))
        while True:
            line = remote.line()
            if line is None:
                raise RuntimeError("Could not start the install on the device")
            if line == "@@ready":
                break
            if line.strip():
                print(line, end="\r\n")

        for a in apps:
            progress.start(a)
            attempted.add(a["package"])
            path = os.path.join(tmp, a["file"])
            progress.show("Downloading", 0)
            problem = None
            if not download(a, path, progress):
                problem = "Download failed"
            elif sha256_of(path) != a["sha256"]:
                problem = "Skipped, SHA-256 does not match"
            else:
                progress.show("Copying", 30)
                if not ssh.copy(host, [path], remote_dir):
                    problem = "Copy to the device failed"
            ssh.touch(host, f"{remote_dir}/{a['file']}.{'skip' if problem else 'ready'}")
            if problem:
                failed[a["package"]] = (a["title"], [problem])
                progress.end("Failed")
                continue
            progress.show("Installing", 40)
            _follow(remote, a, progress, done, failed)
        remote.wait()
    finally:
        ssh.remove_temp_dir(host, remote_dir)


def _follow(remote, app, progress, done, failed):
    """Follow the apt progress until one installation ends."""
    log = []
    while True:
        line = remote.line()
        if line is None:
            raise RuntimeError("The script on the device stopped early")
        parts = line.split(":")
        if len(parts) >= 3 and parts[0] in ("dlstatus", "pmstatus"):
            try:
                percent = float(parts[2])
            except ValueError:
                continue
            # dlstatus is fetching dependencies, pmstatus is installing
            base, width = (40, 20) if parts[0] == "dlstatus" else (40, 59)
            progress.show(percent=base + percent * width / 100)
        elif line.startswith("@@done "):
            if line.split()[-1] == "fail":
                failed[app["package"]] = (app["title"], log)
                progress.end("Failed")
            else:
                done.add(app["package"])
                progress.end("Skip" if line.split()[-1] == "skip" else "Done.")
            return
        elif line.strip():
            log.append(line)


def install(host, apps, tmp, total, action="Install"):
    """Install one app at a time. After a disconnect, reconnect and resume with the unfinished apps.

    Apps whose version is already installed are skipped without downloading.

    Args:
        host: user@host.
        apps: apps returned by catalog.resolve().
        tmp: local working folder.
        total: number of requested items. The excess over apps counts as failed before starting.
        action: display name, Install or Update.

    Returns:
        1 if anything failed, otherwise 0.
    """
    progress, done, failed = Progress(action, total, total - len(apps)), set(), {}
    attempted = set()  # apps this run has started installing

    def run(resumed):
        # apps whose version is already installed are neither downloaded nor sent
        """One pass. Called again after a disconnect."""
        ssh.status("Checking installed apps...")
        installed = installed_versions(host)
        for a in left(apps, done, failed):
            if installed.get(a["package"]) == a["version"]:
                progress.start(a)
                done.add(a["package"])
                # installed just before the disconnect: Done, not Skip
                progress.end("Done." if a["package"] in attempted else "Skip")
        pending = left(apps, done, failed)
        if pending:
            progress.redraw_below()
            _install_pass(host, pending, tmp, progress, done, failed, attempted)

    return run_to_end(host, apps, progress, done, failed, run)
