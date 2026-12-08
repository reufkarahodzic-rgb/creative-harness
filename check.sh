#!/bin/sh
# The harness gate: python3 check.py with the same arguments (--no-tests, --staged).
exec python3 "$(dirname "$0")/check.py" "$@"
