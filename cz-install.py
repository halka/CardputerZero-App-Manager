#!/usr/bin/env python3
"""Install, inspect, update and remove cardputer.cc apps on a CardputerZero over SSH.

Usage (set CZ_HOST=user@192.168.1.20):
  ./cz-install.py urls.txt                 # install (the word "install" can be omitted)
  ./cz-install.py list                     # store apps on the device
  ./cz-install.py update                   # update every outdated app
  ./cz-install.py update urls.txt          # update only the listed apps
  ./cz-install.py remove MTHF              # remove (asks first; --yes skips the question)
  ./cz-install.py status --watch 5         # show the device and link status every 5 seconds
  ./cz-install.py web --port 8080          # use it from a browser

A target is a URL (https://cardputer.cc/#/apps/MTHF), a share code (MTHF),
or a file with one of those per line ('-' for standard input).
--dry-run shows the targets without changing anything.

The implementation lives in the cz package (entry point: cz/cli.py).
"""
import sys

sys.dont_write_bytecode = True

from cz import cli  # noqa: E402

if __name__ == "__main__":
    cli.entry()
