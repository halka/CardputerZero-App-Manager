"""Shared parts of the scripts run on the device (bash fragments).

REPAIR cleans up dpkg, WIFI pauses power saving and SWAP adds temporary swap.
WIFI and SWAP are restored by a trap on exit.
"""
import os
import shlex


# clean up an interrupted installation; finishes at once if there is nothing to do.
# only waits while another apt is running (lock held)
REPAIR = [
    "for i in $(seq 100); do",
    "  dpkg --configure -a </dev/null >repair.log 2>&1 && break",
    "  grep -qi 'lock' repair.log || break; sleep 3",
    "done",
    "if ! dpkg --configure -a </dev/null >repair.log 2>&1; then",
    '  echo "Warning: dpkg --configure -a failed"; tail -n 8 repair.log',
    "fi",
]
# Wi-Fi power saving can stall the connection, so turn it off during the task and restore it afterwards
WIFI = [
    'IW=$(command -v iw || echo /usr/sbin/iw)',
    'saved=""',
    'restore_wifi() { for i in $saved; do "$IW" dev "$i" set power_save on; done; }',
    "trap restore_wifi EXIT",
    "wifi_off() {  # reconnecting can turn it back on, so call it as often as needed",
    """  for i in $("$IW" dev 2>/dev/null | awk '$1 == "Interface" {print $2}'); do""",
    '    [ "$("$IW" dev "$i" get power_save 2>/dev/null)" = "Power save: on" ] || continue',
    '    driver=$(basename "$(readlink -f "/sys/class/net/$i/device/driver" 2>/dev/null)")',
    '    if "$IW" dev "$i" set power_save off; then',
    '      case " $saved " in *" $i "*) ;; *) saved="$saved $i" ;; esac',
    '      echo "Wi-Fi $i ($driver): power save turned off for this task"',
    '    else echo "Warning: could not turn off Wi-Fi power save on $i"; fi',
    "  done",
    "}",
    "wifi_off",
]
APT = "apt-get -o DPkg::Lock::Timeout=300"


# for low-memory devices: create swap on the SD card only during the task, then undo it.
# making it permanent is up to the user (DEVICE_SETUP.md)
SWAP_FILE = os.environ.get("CZ_SWAP_FILE", "/var/cz-swap")
SWAP = [
    f"PERMANENT={shlex.quote(SWAP_FILE)}",
    'TEMP="$PERMANENT-tmp"',
    """swap_active() { swapon --show=NAME --noheadings 2>/dev/null | grep -qxF "$1"; }""",
    "swap_off() {",
    "  # keep an old script left over from a disconnect from removing the swap of a newer run",
    '  [ "$(cat "$TEMP.owner" 2>/dev/null)" = "$$" ] || return 0',
    '  swapoff "$TEMP" 2>/dev/null',
    '  if swap_active "$TEMP"; then echo "Warning: temporary swap is still in use: $TEMP"; return 0; fi',
    '  rm -f "$TEMP" "$TEMP.owner"',
    "}",
    "swap_on() {",
    '  swap_active "$PERMANENT" && return 0  # the user made swap permanent: add nothing',
    '  if swap_active "$TEMP"; then echo "$$" >"$TEMP.owner"; return 0; fi  # take over what a previous run left',
    """  free=$(df -Pk "$(dirname "$TEMP")" | awk 'NR==2{print $4}')""",
    '  if [ "${free:-0}" -lt 2097152 ]; then',
    '    echo "Temporary swap skipped: not enough free space (2 GB needed)"; return 0',
    "  fi",
    '  echo "$$" >"$TEMP.owner"',
    '  rm -f "$TEMP"',
    '  if (umask 077; fallocate -l 1G "$TEMP") && mkswap "$TEMP" >/dev/null && swapon -p 10 "$TEMP"; then',
    '    echo "Temporary 1 GB swap enabled for this task"',
    '  else echo "Warning: could not enable temporary swap"; swap_off; fi',
    "}",
    "trap 'swap_off; restore_wifi' EXIT",
    "swap_on",
]


def header(remote_dir, swap=False):
    """The top of every script.

    Args:
        remote_dir: working folder on the device.
        swap: whether to use temporary swap (install and update).
    """
    lines = [
        "#!/bin/bash",
        "export DEBIAN_FRONTEND=noninteractive",
        f"cd {shlex.quote(remote_dir)} || exit 1",
        "failed=0",
    ]
    # set up swap before the dpkg cleanup
    return lines + WIFI + (SWAP if swap else []) + REPAIR
