"""Build the bash scripts that run with sudo on the device."""
import shlex

from .snippets import APT, header


def install_script(apps, remote_dir):
    """Install script: waits for each file to arrive from your computer, then installs it.

    In its output, @@ready means prepared and @@done <package> <ok|skip|fail> is the result of one app.
    After sending a file, your computer creates <file>.ready (or <file>.skip if it cannot be sent).
    """
    lines = header(remote_dir, swap=True) + [
        f'{APT} update </dev/null >update.log 2>&1 || echo "Warning: apt-get update failed"',
        "echo @@ready",
        "one() {  # args: package version file",
        "  waited=0",
        '  until [ -e "$3.ready" ] || [ -e "$3.skip" ]; do',
        f"    [ -d {shlex.quote(remote_dir)} ] || exit 1",
        '    sleep 0.3; waited=$((waited+1)); [ "$waited" -gt 4000 ] && exit 1',
        "  done",
        '  if [ -e "$3.skip" ]; then return; fi',
        "  wifi_off >/dev/null",
        '  if [ "$(dpkg-query -W -f=\'${Status} ${Version}\' "$1" 2>/dev/null)" = "install ok installed $2" ]; then',
        '    echo "@@done $1 skip"; return',
        "  fi",
        f'  if {APT} install -y -o APT::Status-Fd=3 "./$3" </dev/null 3>&1 >"$3.log" 2>&1; then',
        '    echo "@@done $1 ok"',
        '  else code=$?; tail -n 8 "$3.log"',
        '    if [ "$code" -eq 137 ]; then echo "apt-get was killed, most likely out of memory on the device"; fi',
        '    dpkg --configure -a </dev/null >>"$3.log" 2>&1',
        '    echo "@@done $1 fail"; failed=1; fi',
        "}",
    ]
    for a in apps:
        lines.append("one " + " ".join(shlex.quote(a[k]) for k in ("package", "version", "file")))
    lines.append("exit $failed")
    return "\n".join(lines) + "\n"


def remove_script(apps, remote_dir):
    """Remove script. An app is left alone if removing it would also remove other packages.

    In its output, @@start <package> is the start and @@done <package> <ok|skip|fail> is the result of one app.
    """
    lines = header(remote_dir) + [
        "finish() {  # args: package result",
        '  echo "@@done $1 $2"; if [ "$2" = fail ]; then failed=1; fi',
        "}",
        "one() {  # args: package",
        '  echo "@@start $1"',
        "  wifi_off >/dev/null",
        '  if [ "$(dpkg-query -W -f=\'${Status}\' "$1" 2>/dev/null)" != "install ok installed" ]; then',
        '    finish "$1" skip; return',
        "  fi",
        f'  if ! plan=$({APT} -s remove "$1" </dev/null 2>&1); then echo "$plan" | tail -n 8; finish "$1" fail; return; fi',
        """  others=$(echo "$plan" | awk -v p="$1" '$1 == "Remv" && $2 != p {print $2}' | tr '\\n' ' ')""",
        '  if [ -n "$others" ]; then echo "Removing $1 would also remove $others"; finish "$1" fail; return; fi',
        f'  if {APT} remove -y "$1" </dev/null >"$1.log" 2>&1; then finish "$1" ok',
        '  else tail -n 8 "$1.log"; finish "$1" fail; fi',
        "}",
    ]
    lines += [f"one {shlex.quote(a['package'])}" for a in apps]
    lines.append("exit $failed")
    return "\n".join(lines) + "\n"
