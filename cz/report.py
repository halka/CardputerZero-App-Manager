"""Show targets and lists: lines starting with @@ in web mode, tables in the CLI."""
import json

from . import ssh


def show_plan(apps, errors=()):
    """Names and versions of the resolved apps. errors lists the targets that cannot be installed."""
    if ssh.WEB:
        rows = [{"package": a["package"], "name": a["title"], "version": a["version"],
                 "state": "Waiting"} for a in apps]
        rows += [{"package": "", "name": e.split(": ")[0], "version": "-",
                  "state": "Not found" if "not in the store" in e else "Invalid"} for e in errors]
        print("@@plan " + json.dumps(rows), flush=True)
        return
    if apps:
        width = max(len(a["title"]) for a in apps)
        width = max(width, len("Name"))
        print(f"{'Code':<6} {'Name':<{width}}  Version")
        for a in apps:
            print(f"{a['code']:<6} {a['title']:<{width}}  {a['version']}")
    print(flush=True)


def show_list(rows):
    """Print the table of installed apps for the CLI. rows is the result of app_rows()."""
    if not rows:
        print("No store apps on this device.")
        return
    print(f"{'Code':<8} {'Package':<26} {'Installed':<16} Latest")
    for r in rows:
        mark = "  (update available)" if r["update"] else ""
        print(f"{r['code']:<8} {r['package']:<26} {r['installed']:<16} {r['latest']}{mark}")
