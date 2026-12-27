"""Command line parsing and dispatch.

See cz-install.py for usage. Web mode also runs this entry point as a child process for every operation.
"""
import argparse
import json
import os
import subprocess
import sys
import tempfile

from . import catalog, device, installer, inventory, remover, report, ssh


COMMANDS = ("install", "list", "update", "remove", "status", "web")


def read_targets(targets, parser):
    """Read the arguments (URLs, codes, list files, '-') and return the result of catalog.parse_codes()."""
    lines = []
    for t in targets:
        if t == "-":
            lines += sys.stdin.read().splitlines()
        elif os.path.isfile(t):
            with open(t, encoding="utf-8") as f:
                lines += f.read().splitlines()
        elif t.endswith(".txt"):
            parser.error(f"list file not found: {os.path.abspath(t)}")
        else:
            lines.append(t)
    return catalog.parse_codes(lines)


def parse_args():
    """Parse the command line. Returns (parser, arguments)."""
    ap = argparse.ArgumentParser(description="Manage cardputer.cc apps on a CardputerZero")
    ap.add_argument("args", nargs="*", metavar="[install|list|update|remove|status|web] TARGET",
                    help="app URL, share code, or a file listing them")
    ap.add_argument("--host", default=os.environ.get("CZ_HOST"), help="user@host (or set CZ_HOST)")
    ap.add_argument("--dry-run", action="store_true", help="show what would happen without changing anything")
    ap.add_argument("-y", "--yes", action="store_true", help="remove without asking")
    ap.add_argument("--port", type=int, default=8080, help="port for web mode (default 8080)")
    ap.add_argument("--watch", type=float, default=0, metavar="SECONDS",
                    help="status: repeat every SECONDS")
    return ap, ap.parse_intermixed_args()


def main():
    """Check the arguments, load the catalog and run the command. Returns the exit code."""
    ap, args = parse_args()
    targets = list(args.args)
    command = targets.pop(0) if targets and targets[0] in COMMANDS else "install"
    if command == "web":
        if targets:
            ap.error("web takes no targets")
        if not 0 < args.port < 65536:
            ap.error("--port must be between 1 and 65535")
        from cz import web
        web.serve(args.port)
        return 0
    if command == "status":
        if targets:
            ap.error("status takes no targets")
        if not args.host or args.host.startswith("-"):
            ap.error("set the device with --host or CZ_HOST")
        try:
            return device.watch(args.host, args.watch)
        except KeyboardInterrupt:
            return 0
    if command in ("install", "remove") and not targets:
        ap.error("specify at least one target")
    if command == "list" and targets:
        ap.error("list takes no targets")

    # only "install --dry-run" runs without connecting to the device
    offline = command == "install" and args.dry_run
    if not offline and (not args.host or args.host.startswith("-")):
        ap.error("set the device with --host or CZ_HOST")

    codes, bad = read_targets(targets, ap)
    errors = [f"{b}: not a valid app URL or code" for b in bad]
    if targets and not codes:
        print("\n".join(errors) or "No targets.", file=sys.stderr)
        return 1

    with tempfile.TemporaryDirectory() as tmp:
        if targets:
            ssh.status("Analyzing URLs...")
        registry = catalog.load_registry(tmp)
        if targets:
            apps, more = catalog.resolve(codes, registry)
            errors += more
            # for update, the list is shown after comparing with the device
            if command == "install":
                report.show_plan(apps, errors)
            elif command != "update" or not ssh.WEB:
                report.show_plan(apps)
        else:  # list and "update all" look at the whole catalog
            apps, _ = catalog.resolve(catalog.all_codes(registry), registry)
        for e in errors:
            print(e, file=sys.stderr)
        if targets and not apps:
            return 1
        if offline:
            return 1 if errors else 0

        print(f"\nConnecting to {args.host}", flush=True)
        status = run(command, args, apps, targets, tmp, len(errors))
        return 1 if status or errors else 0


def run(command, args, apps, targets, tmp, error_count):
    """Connect and run install, list, update or remove."""
    host = args.host
    if command == "install":
        ssh.output(host, "true")  # first connection: if it fails here, do not retry
        return installer.install(host, apps, tmp, len(apps) + error_count)

    ssh.output(host, "true")
    installed, old = inventory.inventory(host, apps)
    if command == "list":
        rows = inventory.app_rows(apps, installed, old)
        if ssh.WEB:
            print("@@apps " + json.dumps(rows), flush=True)
            print("@@catalog " + json.dumps(inventory.catalog_rows(apps, installed, old)), flush=True)
        else:
            report.show_list(rows)
        return 0

    if targets:
        label = "skipped" if command == "update" else "nothing to remove"
        for a in apps:
            if a["package"] not in installed:
                print(f"Not installed, {label}: {a['package']}")

    if command == "update":
        for a in old:
            print(f"Update: {a['package']} {installed[a['package']]} -> {a['version']}")
        if not old:
            print("No updates.")
        elif not args.dry_run:
            if ssh.WEB:
                report.show_plan(old)
            return installer.install(host, old, tmp, len(old), "Update")
        return 0

    todo = [a for a in apps if a["package"] in installed]
    for a in todo:
        print(f"To remove: {a['package']} {installed[a['package']]}")
    if args.dry_run:
        return 0
    ok = args.yes or not todo  # nothing to remove, nothing to ask
    if not ok and sys.stdin.isatty():
        ok = input("Remove? [y/N] ").strip().lower() == "y"
    if not ok:
        print("Cancelled.")
        return 1
    return remover.remove(host, apps, installed, tmp, len(apps) + error_count)


def entry():
    """Pick the exit code and exit. Expected failures are reported without a traceback."""
    try:
        sys.exit(main())
    except subprocess.CalledProcessError as e:
        sys.exit(f"Failed ({e.cmd[0]}, exit code {e.returncode})")
    except ssh.Lost:
        sys.exit("Connection lost and could not be restored.")
