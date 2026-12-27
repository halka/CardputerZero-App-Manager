"""Running with reconnect and summarizing results, shared by install and remove."""
from . import ssh


def left(apps, done, failed):
    """Apps that neither succeeded nor failed yet. done is a set of package names; failed is keyed by package name."""
    return [a for a in apps if a["package"] not in done and a["package"] not in failed]


def run_to_end(host, apps, progress, done, failed, run):
    """Run run while handling disconnects, mark the remaining apps as failed and print the summary.

    Args:
        run: the operation passed to ssh.with_reconnect().

    Returns:
        1 if even one failed, otherwise 0.
    """
    gave_up = None
    try:
        ssh.with_reconnect(host, run)
    except ssh.Lost:
        gave_up = "Connection lost and could not be restored"
    except RuntimeError as e:
        gave_up = str(e)

    for a in left(apps, done, failed):
        failed[a["package"]] = (a["title"], [gave_up or "Not processed"])
        progress.start(a)
        progress.end("Failed")
    print()
    for title, log in failed.values():
        print(f"Failed: {title}")
        for line in log:
            print(f"  {line}")
    if not progress.failed:
        print("Done.")
    return 1 if failed else 0
