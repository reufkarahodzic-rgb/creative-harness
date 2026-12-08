#!/usr/bin/env bash
# Install or refresh the harness on this Mac (README, "Install, update").
#
#   bash ~/creative-harness/install.sh              links, commit check, then settings (asks first)
#   bash ~/creative-harness/install.sh --yes        the same, applying the settings without asking
#   bash ~/creative-harness/install.sh --dry-run    show what it would do, change nothing
#   bash ~/creative-harness/install.sh --check      only list what this Mac is missing
#   bash ~/creative-harness/install.sh --links-only only the links (link-skills.sh calls this)
#
# Links CLAUDE.md, every skill in skills/ and vendor/, every worker in agents/ and every hook in
# hooks/ into ~/.claude, so edits here apply at once. Nothing real is deleted: a real file or folder
# in the way is moved to ~/.claude/.pre-harness/<time>/ and named in the output. Only a link into
# the repo whose target is gone (a retired skill, worker or hook) is removed. Run it again after a
# skill, worker or hook is added, retired or renamed.
set -euo pipefail

REPO="$(cd "$(dirname "$0")" && pwd -P)"
C="$HOME/.claude"
STAMP="$(date +%Y%m%d-%H%M%S)"
ASIDE="$C/.pre-harness/$STAMP"
MODE="install"; YES=0
for a in "$@"; do
  case "$a" in
    --dry-run) MODE="dry" ;; --check) MODE="check" ;; --links-only) MODE="links" ;; --yes) YES=1 ;;
    -h|--help) sed -n '2,13p' "$0"; exit 0 ;;
    *) echo "unknown option: $a (see --help)"; exit 1 ;;
  esac
done
DRY=0; [ "$MODE" = dry ] && DRY=1

say() { printf '%s\n' "$*"; }
run() { if [ $DRY = 1 ]; then say "  would: $*"; else "$@"; fi; }

# --- What this Mac is missing (reported, never installed) ---------------------------------
check_mac() {
  local miss=()
  [ "$REPO" = "$(cd "$HOME/creative-harness" 2>/dev/null && pwd -P)" ] || miss+=("the repo at ~/creative-harness (skills point there; it is at $REPO)")
  for t in git /usr/bin/python3 ffmpeg ffprobe node npx; do command -v "$t" >/dev/null 2>&1 || miss+=("$t"); done
  command -v yt-dlp >/dev/null 2>&1 || miss+=("yt-dlp (the watch skill)")
  command -v gh >/dev/null 2>&1 && gh auth status >/dev/null 2>&1 || miss+=("GitHub login: gh auth login && gh auth setup-git")
  git -C "$REPO" remote get-url origin >/dev/null 2>&1 || miss+=("a GitHub remote for the repo")
  [ -f "$HOME/.claude/scheduled-tasks/harness-garden/SKILL.md" ] || miss+=("the weekly gardener task: in a Claude session on this Mac, say 'set up the weekly gardener'")
  [ -x "$HOME/.cache/watch/whisperx-venv/bin/python" ] || miss+=("WhisperX venv (~/.cache/watch/whisperx-venv), for creative-review transcripts")
  if [ ${#miss[@]} -eq 0 ]; then say "This Mac has everything the harness checks for."
  else say "Missing on this Mac (install these yourself):"; for m in "${miss[@]}"; do say "  - $m"; done; fi
  say "Not checked: the VidLab key (only skills/models/scripts/vidlab.py touches the Keychain; store it there yourself)."
}

# --- Links ----------------------------------------------------------------------------------
moved=0; linked=0; relinked=0; removed=0
link() { # link <source> <target>
  local src="$1" dst="$2" name; name="$(basename "$dst")"
  if [ -L "$dst" ]; then
    [ "$(readlink "$dst")" = "$src" ] && return
    say "  relink $name (was → $(readlink "$dst"))"; run ln -sfn "$src" "$dst"; relinked=$((relinked+1)); return
  fi
  if [ -e "$dst" ]; then
    say "  move aside $dst → $ASIDE/"; run mkdir -p "$ASIDE/$(basename "$(dirname "$dst")")"
    run mv "$dst" "$ASIDE/$(basename "$(dirname "$dst")")/$name"; moved=$((moved+1))
  fi
  run ln -sfn "$src" "$dst"; linked=$((linked+1))
}

do_links() {
  run mkdir -p "$C/skills" "$C/agents" "$C/hooks"
  link "$REPO/CLAUDE.md" "$C/CLAUDE.md"
  for d in "$REPO"/skills/*/ "$REPO"/vendor/*/; do
    local n; n="$(basename "$d")"
    case "$n" in _*|.*|synced) continue ;; esac
    [ -f "$d/SKILL.md" ] && link "${d%/}" "$C/skills/$n"
  done
  for f in "$REPO"/agents/*.md; do link "$f" "$C/agents/$(basename "$f")"; done
  for f in "$REPO"/hooks/*.py; do [ $DRY = 1 ] || chmod +x "$f"; link "$f" "$C/hooks/$(basename "$f")"; done
  # Links that point into the repo at something that is gone (a retired skill moved to retired/): the
  # link goes, since its target already has. Links elsewhere and real files stay (decision 0015).
  for l in "$C"/skills/* "$C"/agents/* "$C"/hooks/*; do
    [ -L "$l" ] || continue
    case "$(readlink "$l")" in "$REPO"/*)
      [ -e "$l" ] || { say "  remove link $l (its target in the repo is gone)"; run rm "$l"; removed=$((removed+1)); } ;;
    esac
  done
  say "Links: $linked new, $relinked changed, $removed removed, $moved moved aside${moved:+$( [ $moved -gt 0 ] && echo " into $ASIDE")}."
}

# --- Main -------------------------------------------------------------------------------------
case "$MODE" in
  check) check_mac; exit 0 ;;
  links) do_links; exit 0 ;;
esac

say "Harness: $REPO"
do_links
if [ "$(git -C "$REPO" config --get core.hooksPath || true)" != ".githooks" ]; then
  say "Commit check: on (git config core.hooksPath .githooks)"; run git -C "$REPO" config core.hooksPath .githooks
fi

say "Settings for $C/settings.json:"
/usr/bin/python3 "$REPO/settings/apply.py" --dry-run
if [ $DRY = 0 ] && /usr/bin/python3 "$REPO/settings/apply.py" --dry-run | grep -q '^Would add'; then
  if [ $YES = 1 ]; then /usr/bin/python3 "$REPO/settings/apply.py"
  elif [ -t 0 ]; then
    read -r -p "Apply these settings? [y/N] " ans
    if [ "${ans:-n}" = y ] || [ "${ans:-n}" = Y ]; then /usr/bin/python3 "$REPO/settings/apply.py"; else say "Settings left as they were."; fi
  else say "Settings left as they were: run again with --yes once the user has said yes."; fi
fi
check_mac
say "Done. Start a new session so the links, hooks and settings load."
