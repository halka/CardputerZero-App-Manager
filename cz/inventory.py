"""Find out what is installed on the device. Read-only."""
import shlex

from . import ssh


def installed_versions(host):
    """Installed packages and versions. Read-only, so sudo is not used."""
    out = ssh.output(host, "dpkg-query -W -f='${Package}\\t${Version}\\t${db:Status-Status}\\n'")
    rows = (line.split("\t") for line in out.splitlines())
    return {r[0]: r[1] for r in rows if len(r) == 3 and r[2] == "installed"}


def outdated(host, apps, installed):
    """Apps installed with a version older than the catalog. The device dpkg compares the versions."""
    checks = [
        f"dpkg --compare-versions {shlex.quote(installed[a['package']])} lt "
        f"{shlex.quote(a['version'])} && echo {shlex.quote(a['package'])}"
        for a in apps if a["package"] in installed
    ]
    if not checks:
        return []
    old = set(ssh.output(host, "; ".join(checks) + "; true").split())
    return [a for a in apps if a["package"] in old]


def inventory(host, apps):
    """Installed apps and those with updates. Read again after a disconnect."""
    def read(resumed):
        """Read what is installed and what can be updated."""
        installed = installed_versions(host)
        return installed, outdated(host, apps, installed)
    return ssh.with_reconnect(host, read)


def app_rows(apps, installed, old):
    """Rows for the list view: installed apps only, ordered by package name.

    Args:
        apps: apps from the catalog.
        installed: result of installed_versions().
        old: apps that have an update.
    """
    old = {a["package"] for a in old}
    return [{"code": a["code"], "name": a["title"], "package": a["package"],
             "installed": installed[a["package"]], "latest": a["version"],
             "update": a["package"] in old, "about": a.get("about", "")}
            for a in sorted(apps, key=lambda a: a["package"]) if a["package"] in installed]


def catalog_rows(apps, installed, old):
    """Every store app ordered by name, for the Install list. installed is empty if not installed.

    Args:
        apps: every app in the catalog.
        installed: result of installed_versions().
        old: apps that have an update.
    """
    old = {a["package"] for a in old}
    return [{"code": a["code"], "name": a["title"], "package": a["package"], "latest": a["version"],
             "installed": installed.get(a["package"], ""), "update": a["package"] in old,
             "summary": a.get("summary", ""), "about": a.get("about", "")}
            for a in sorted(apps, key=lambda a: (a["title"].lower(), a["package"]))]
