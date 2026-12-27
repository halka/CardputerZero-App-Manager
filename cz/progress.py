"""Counts for the whole task and the state and bar of the current app. Shared by install, update and remove."""
import json
import sys

from .ssh import WEB

KINDS = {"Done.": "finished", "Failed": "failed", "Skip": "skipped"}


class Progress:
    """Holds and shows the counts (Finished / Failed / Skipped) and the progress of the current app.

    Web mode prints JSON on @@progress lines; the CLI redraws the same place.
    """
    def __init__(self, action, total, failed=0):
        """action is Install, Update or Remove. failed counts the items known to be impossible before starting."""
        self.action, self.total = action, total
        self.finished, self.failed, self.skipped = 0, failed, 0
        self.name, self.package, self.state, self.percent = "", "", "", 0
        self.drawn = 0
        self.tty = sys.stdout.isatty()

    def start(self, app):
        """Start the next app. app is a dict with title and package."""
        self.name, self.package = app["title"], app["package"]
        self.state, self.percent = "", 0

    def redraw_below(self):
        """After another message, draw below it instead of overwriting."""
        self.drawn = 0

    def show(self, state=None, percent=None):
        """Update state and percentage. The percentage never goes back; nothing is printed if unchanged."""
        before = (self.state, self.percent)
        self.state = state or self.state
        if percent is not None:
            self.percent = max(self.percent, min(100, int(percent)))  # never go back
        if (self.state, self.percent) != before:
            self._draw()

    def end(self, state):
        """End the current app with Done., Failed or Skip."""
        kind = KINDS[state]
        setattr(self, kind, getattr(self, kind) + 1)
        self.state = state
        if state != "Failed":
            self.percent = 100
        self._draw()

    def _draw(self):
        """Print the current content."""
        count = self.finished + self.failed + self.skipped
        if WEB:
            print("@@progress " + json.dumps(
                {"action": self.action, "count": count, "total": self.total,
                 "finished": self.finished, "failed": self.failed, "skipped": self.skipped,
                 "name": self.name, "package": self.package,
                 "state": self.state, "percent": self.percent}), flush=True)
            return
        filled = self.percent // 5
        lines = [f"{self.action} {count}/{self.total}",
                 f"{self.finished} Finished",
                 f"{self.failed} Failed",
                 f"{self.skipped} Skipped",
                 f"App: {self.name}",
                 f"Status: {self.state}",
                 f"[{'|' * filled}{'.' * (20 - filled)}] {self.percent}%"]
        if self.tty and self.drawn:
            sys.stdout.write(f"\033[{self.drawn}F\033[J")
        # during ssh -t the terminal is in raw mode, so \r is also needed to return to the line start
        end = "\r\n" if self.tty else "\n"
        print(end.join(lines), end=end, flush=True)
        self.drawn = len(lines)
