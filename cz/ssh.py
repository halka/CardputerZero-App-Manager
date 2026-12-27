"""SSH connection, including disconnect detection and automatic reconnect."""
import atexit
import os
import shlex
import subprocess
import sys
import time

# web mode has no terminal, so the sudo password is passed on standard input
WEB = os.environ.get("CZ_WEB") == "1"
SUDO = "sudo -S -p ''" if WEB else "sudo"
RETRIES = 5
RETRY_DELAY = float(os.environ.get("CZ_RETRY_DELAY", "3"))

# the connection is reused within this process only; about 15 seconds of silence counts as disconnected
OPTS = ["-o", "ControlMaster=auto", "-o", f"ControlPath=/tmp/cz-{os.getpid()}-%C",
        "-o", "ControlPersist=60", "-o", "LogLevel=ERROR", "-o", "ConnectTimeout=10",
        "-o", "ServerAliveInterval=5", "-o", "ServerAliveCountMax=3"]
if WEB:
    # never send a password to a host that has not been verified
    OPTS += ["-o", "StrictHostKeyChecking=yes", "-o", "NumberOfPasswordPrompts=1"]

_connected = set()  # hosts reached at least once: only these are retried


class Lost(Exception):
    """The connection dropped."""


def status(text):
    """Progress message for the user. Prefixed with @@status in web mode."""
    print(f"@@status {text}" if WEB else text, flush=True)


def sudo_input():
    """The password line given to sudo -S (web mode)."""
    return (os.environ.get("CZ_PASSWORD", "") + "\n").encode()


def close(host):
    """Close the reused connection."""
    subprocess.run(["ssh", *OPTS, "-O", "exit", host], stdin=subprocess.DEVNULL,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def alive(host):
    """Whether the device can be reached now."""
    return subprocess.run(["ssh", *OPTS, host, "true"], stdin=subprocess.DEVNULL,
                          stdout=subprocess.DEVNULL).returncode == 0


def check_lost(host):
    """Check whether a failed operation was caused by a disconnect."""
    if host in _connected and not alive(host):
        raise Lost


def output(host, command):
    """Run command on the device and return its output. Lost on disconnect; exit if the first connection fails."""
    result = subprocess.run(["ssh", *OPTS, host, command], stdin=subprocess.DEVNULL,
                            stdout=subprocess.PIPE, text=True)
    if result.returncode == 255:
        if host in _connected:
            raise Lost
        sys.exit("Could not connect. Check host, user and password.")
    result.check_returncode()
    if host not in _connected:
        _connected.add(host)
        atexit.register(close, host)
    return result.stdout


def copy(host, files, remote_dir):
    """Send files to remote_dir on the device. False on failure, Lost on disconnect."""
    done = subprocess.run(["scp", "-q", *OPTS, *files, f"{host}:{remote_dir}/"],
                          stdin=subprocess.DEVNULL)
    if done.returncode:
        check_lost(host)
    return done.returncode == 0


def touch(host, path):
    """Create an empty file on the device (a signal to the script)."""
    if subprocess.run(["ssh", *OPTS, host, f"touch {shlex.quote(path)}"],
                      stdin=subprocess.DEVNULL).returncode:
        check_lost(host)


def make_temp_dir(host):
    """Create a working folder on the device and return its path."""
    return output(host, "mktemp -d /tmp/cz-install.XXXXXX").strip()


def remove_temp_dir(host, remote_dir):
    """Delete the working folder on the device."""
    subprocess.run(["ssh", *OPTS, host, f"rm -rf {shlex.quote(remote_dir)}"],
                   stdin=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def sudo_command(remote_dir, name):
    """Command that runs a script in the working folder with sudo."""
    quoted = shlex.quote(remote_dir)
    return f"chmod 755 {quoted} && {SUDO} bash {quoted}/{name}"


class Remote:
    """Read the output of a script running on the device line by line."""

    def __init__(self, host, command):
        """Start command on the device. From a terminal, sudo can ask for the password."""
        tty = ["-t"] if not WEB and sys.stdin.isatty() else []
        self.proc = subprocess.Popen(["ssh", *tty, *OPTS, host, command],
                                     stdin=subprocess.PIPE if WEB else None,
                                     stdout=subprocess.PIPE)
        if WEB:
            self.proc.stdin.write(sudo_input())
            self.proc.stdin.close()
        self.buffer = b""

    def line(self):
        """The next line, or None at the end. Lost on disconnect."""
        while b"\n" not in self.buffer:
            chunk = os.read(self.proc.stdout.fileno(), 4096)
            if not chunk:
                if self.proc.wait() == 255:
                    raise Lost
                return None
            self.buffer += chunk
            tail = self.buffer.rsplit(b"\n", 1)[-1].decode(errors="replace")
            if "password" in tail.lower() or "\u30d1\u30b9\u30ef\u30fc\u30c9" in tail:  # show the sudo prompt (also in Japanese)
                print(tail, end="", flush=True)
                self.buffer = self.buffer[:self.buffer.rfind(b"\n") + 1]
        line, self.buffer = self.buffer.split(b"\n", 1)
        return line.decode(errors="replace").rstrip("\r")

    def wait(self):
        """Wait for the end and return the exit code."""
        return self.proc.wait()


def with_reconnect(host, operation):
    """Run operation(resumed); after a disconnect, reconnect and run it again from where it stopped."""
    for attempt in range(RETRIES + 1):
        try:
            return operation(attempt > 0)
        except Lost:
            if attempt == RETRIES:
                break
            for wait in range(1, RETRIES + 1):
                status(f"Connection lost. Reconnecting ({wait}/{RETRIES})")
                close(host)
                time.sleep(RETRY_DELAY * wait)
                if alive(host):
                    status("Reconnected. Resuming.")
                    break
            else:
                break
    raise Lost
