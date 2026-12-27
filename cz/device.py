"""Read the device and link status. Read-only, so sudo is not used."""
import atexit
import json
import os
import subprocess
import time

from . import ssh

# called every 5 seconds, so the connection is reused; in web mode it lasts as long as the server
OWNER = os.environ.get("CZ_OWNER")
OPTS = [o if not o.startswith("ControlPath=") else f"ControlPath=/tmp/cz-s{OWNER or os.getpid()}-%C"
        for o in ssh.OPTS]
OPTS = [o if not o.startswith("ControlPersist=") else "ControlPersist=30" for o in OPTS]

COMMAND = """
echo "uptime=$(cut -d. -f1 /proc/uptime 2>/dev/null)"
echo "temp=$(cat /sys/class/thermal/thermal_zone0/temp 2>/dev/null)"
echo "battery=$(cat /sys/class/power_supply/*/capacity 2>/dev/null | head -n 1)"
echo "charging=$(cat /sys/class/power_supply/*/status 2>/dev/null | head -n 1)"
echo "disk=$(df -Pk / 2>/dev/null | awk 'NR==2{print $4" "$2}')"
echo "memory=$(awk '/^MemTotal/{t=$2}/^MemAvailable/{a=$2}END{if(t)print a" "t}' /proc/meminfo 2>/dev/null)"
echo "wifi=$(awk 'NR>2{print $4; exit}' /proc/net/wireless 2>/dev/null)"
true
"""


def parse(text):
    """Format the device output for display. Unreadable fields are '-'."""
    raw = dict(line.split("=", 1) for line in text.splitlines() if "=" in line)

    def convert(key, make):
        """Format raw[key] with make. '-' if it cannot be read."""
        try:
            return make(raw.get(key, ""))
        except (ValueError, IndexError):
            return "-"

    def battery(value):
        """Charge level and charging state."""
        charging = raw.get("charging", "").strip()
        return f"{int(value)}%" + (f" ({charging})" if charging else "")

    def pair(value, unit, size):
        """Free and total size."""
        free, total = (int(v) / size for v in value.split())
        digits = 1 if unit == "GB" else 0
        return f"{free:.{digits}f} {unit} free of {total:.{digits}f} {unit}"

    def uptime(value):
        """Uptime."""
        minutes = int(value) // 60
        return f"{minutes // 1440}d {minutes // 60 % 24}h {minutes % 60}m"

    return {
        "battery": convert("battery", battery),
        "temp": convert("temp", lambda v: f"{int(v) / 1000:.1f} °C"),
        "disk": convert("disk", lambda v: pair(v, "GB", 1024 * 1024)),
        "memory": convert("memory", lambda v: pair(v, "MB", 1024)),
        "wifi": convert("wifi", lambda v: f"{int(float(v))} dBm"),
        "uptime": convert("uptime", uptime),
    }


def check(host):
    """Check once. Returns a status dict, or None if the device cannot be reached."""
    start = time.monotonic()
    try:
        # stderr is discarded so that a connection left in the background does not keep the pipe open
        result = subprocess.run(["ssh", *OPTS, host, COMMAND], stdin=subprocess.DEVNULL,
                                stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                text=True, timeout=15)
    except subprocess.TimeoutExpired:
        result = None
    if result is None or result.returncode:
        close(host)  # do not keep a broken connection
        return None
    info = parse(result.stdout)
    info["latency"] = f"{(time.monotonic() - start) * 1000:.0f} ms"
    return info


def close(host):
    """Close the SSH connection reused by the status check."""
    subprocess.run(["ssh", *OPTS, "-O", "exit", host], stdin=subprocess.DEVNULL,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


LABELS = {"latency": "Response", "battery": "Battery", "temp": "CPU temp", "disk": "Disk",
          "memory": "Memory", "wifi": "Wi-Fi", "uptime": "Uptime"}


def show(info):
    """Print the status on one line for the CLI. Offline if info is None."""
    now = time.strftime("%H:%M:%S")
    if info is None:
        print(f"{now}  Offline", flush=True)
    else:
        print(f"{now}  Online  " + "  ".join(f"{LABELS[k]}: {info[k]}" for k in LABELS), flush=True)


def watch(host, interval):
    """Keep printing every interval seconds. Only once if interval is 0."""
    if not OWNER:
        atexit.register(close, host)
    while True:
        start = time.monotonic()
        info = check(host)
        if ssh.WEB:
            if info:
                print("@@device " + json.dumps(info), flush=True)
        else:
            show(info)
        if not interval:
            return 0 if info else 1
        time.sleep(max(0, interval - (time.monotonic() - start)))
