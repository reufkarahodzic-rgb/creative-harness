#!/usr/bin/env bash
# Relink CLAUDE.md, every skill in skills/ and vendor/, every worker and every hook into ~/.claude.
# Kept so older notes still work; install.sh does the linking (and more). Nothing real is deleted: a
# real file or folder in the way is moved to ~/.claude/.pre-harness/<time>/, and only a link whose
# target in the repo is gone (a retired skill) is removed.
exec bash "$(cd "$(dirname "$0")" && pwd)/install.sh" --links-only "$@"
