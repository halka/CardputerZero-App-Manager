#!/bin/sh
# Called by ssh. Answers only password prompts, never other questions.
case "$1" in
  *[Pp]assword*) printf '%s\n' "$CZ_PASSWORD" ;;
  *) exit 1 ;;
esac
