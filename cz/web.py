"""Web mode: operate from a browser on this computer.

Each operation runs cz-install.py as a child process and streams its output to the browser.
The password is only passed in the environment of the child, never written to a file or log.
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(os.path.dirname(HERE), "cz-install.py")
STATIC = os.path.join(HERE, "static")
FILES = {  # only the files listed here are served
    "/": ("index.html", "text/html"),
    "/style.css": ("style.css", "text/css"),
}
# the JavaScript of the page (index.html decides the load order)
SCRIPTS = ("core", "theme", "tables", "progress", "server", "device", "search", "main")
FILES.update({f"/js/{n}.js": (f"js/{n}.js", "text/javascript") for n in SCRIPTS})
NAME = re.compile(r"[A-Za-z0-9_][A-Za-z0-9_.-]*")
busy = threading.Lock()  # only one operation on the device at a time
checking = threading.Lock()  # separate, so the status can be checked during an operation


class Handler(BaseHTTPRequestHandler):
    """Serve the page (GET) and run operations (POST /run)."""
    def log_message(self, *args):
        """No access log."""
        pass

    def allowed_host(self):
        # against DNS rebinding: accept only requests addressed to this computer itself
        """Check that the Host header is a name of this computer."""
        port = self.server.server_address[1]
        return self.headers.get("Host") in (f"127.0.0.1:{port}", f"localhost:{port}")

    def reply(self, code, body, kind="text/plain"):
        """Send a response body."""
        if isinstance(body, str):
            body = body.encode()
        self.send_response(code)
        self.send_header("Content-Type", f"{kind}; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Content-Security-Policy", "default-src 'self'; frame-ancestors 'none'")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        """Serve only the files in FILES."""
        if not self.allowed_host():
            return self.reply(403, "forbidden")
        if self.path not in FILES:
            return self.reply(404, "not found")
        name, kind = FILES[self.path]
        with open(os.path.join(STATIC, name), "rb") as f:
            self.reply(200, f.read(), kind)

    def do_POST(self):
        # pages of other sites cannot send application/json without a preflight check
        """Check the input, prevent concurrent runs and run the operation."""
        if not self.allowed_host() or self.headers.get("Content-Type") != "application/json":
            return self.reply(403, "forbidden")
        try:
            length = int(self.headers.get("Content-Length", 0))
            if self.path != "/run" or not 0 < length <= 100_000:
                raise ValueError
            data = json.loads(self.rfile.read(length))
            command, host, user, password, targets = (
                str(data[k]) for k in ("command", "host", "user", "password", "targets"))
        except (ValueError, KeyError, TypeError):
            return self.reply(400, "Bad request.")
        if command not in ("install", "list", "update", "remove", "status"):
            return self.reply(400, "Unknown command.")
        if not (NAME.fullmatch(host) and NAME.fullmatch(user)):
            return self.reply(400, "Host or user has characters that are not allowed.")
        if "\n" in password or "\r" in password:
            return self.reply(400, "Password must be one line.")
        if command in ("install", "remove") and not targets.strip():
            return self.reply(400, "Choose at least one app.")
        lock = checking if command == "status" else busy
        if not lock.acquire(blocking=False):
            return self.reply(409, "Another task is running. Please wait.")
        try:
            self.run(command, f"{user}@{host}", password, targets.strip())
        finally:
            lock.release()

    def run(self, command, host, password, targets):
        """Run cz-install.py as a child process and stream its output to the browser line by line."""
        args = [sys.executable, "-u", SCRIPT, command]
        if targets and command not in ("list", "status"):
            args.append("-")  # targets go through standard input, never arguments or file names
        if command == "remove":
            args.append("--yes")  # already confirmed in the browser
        env = dict(os.environ, CZ_WEB="1", CZ_HOST=host, CZ_PASSWORD=password, CZ_OWNER=str(os.getpid()),
                   SSH_ASKPASS=self.server.askpass, SSH_ASKPASS_REQUIRE="force")
        proc = subprocess.Popen(args, env=env, stdin=subprocess.PIPE,
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        proc.stdin.write(targets.encode())
        proc.stdin.close()

        self.send_response(200)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Connection", "close")
        self.end_headers()
        connected = True

        def send(data):
            """Send to the browser. Stop sending once the page is closed."""
            nonlocal connected
            if connected:
                try:
                    self.wfile.write(data)
                    self.wfile.flush()
                except OSError:
                    connected = False  # closing the page does not stop the operation on the device

        for line in proc.stdout:
            send(line)
            if b"Host key verification failed" in line:
                send(f"@@status Run `ssh {host}` once in Terminal to trust this host.\n".encode())
        send(f"@@exit {proc.wait()}\n".encode())


def serve(port):
    """Listen on port of 127.0.0.1. Stop with Ctrl-C."""
    with tempfile.TemporaryDirectory() as tmp:
        askpass = os.path.join(tmp, "askpass.sh")
        shutil.copyfile(os.path.join(STATIC, "askpass.sh"), askpass)
        os.chmod(askpass, 0o700)
        try:
            server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
        except OSError as e:
            sys.exit(f"Cannot use port {port}: {e.strerror}")
        server.askpass = askpass
        print(f"Open http://127.0.0.1:{port}/ in a browser (Ctrl-C to stop)", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            print("\nStopped.")
        finally:
            server.server_close()
