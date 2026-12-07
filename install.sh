#!/usr/bin/env bash
# Install the google-scholar-search skill for one or more coding agents.
#
#   ./install.sh                 Claude Code + Codex/Gemini shared folder (default)
#   ./install.sh claude codex    pick agents: claude, codex, gemini, agents
#   ./install.sh --link all      symlink instead of copy (edits in this repo go live)
#   ./install.sh --uninstall all remove the installed skill
#
# Folders (user level):
#   claude  ~/.claude/skills/        Claude Code
#   agents  ~/.agents/skills/        shared Agent Skills folder: Codex CLI, Gemini CLI,
#                                    OpenCode, Cursor and others read it
#   codex   same as agents           (Codex CLI's user-level skills folder)
#   gemini  ~/.gemini/skills/        Gemini CLI's own folder (only if you prefer it over agents)
set -euo pipefail

NAME="google-scholar-search"
SRC="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/skills/$NAME"
MODE="copy"
ACTION="install"
TARGETS=()

for arg in "$@"; do
  case "$arg" in
    --link) MODE="link" ;;
    --uninstall) ACTION="uninstall" ;;
    -h|--help) sed -n '2,15p' "$0"; exit 0 ;;
    all) TARGETS+=(claude agents) ;;
    claude|codex|gemini|agents) TARGETS+=("$arg") ;;
    *) echo "Unknown option: $arg (try --help)" >&2; exit 2 ;;
  esac
done
[ ${#TARGETS[@]} -eq 0 ] && TARGETS=(claude agents)

dir_for() {
  case "$1" in
    claude) echo "$HOME/.claude/skills" ;;
    codex|agents) echo "$HOME/.agents/skills" ;;
    gemini) echo "$HOME/.gemini/skills" ;;
  esac
}

done_dirs=" "
for t in "${TARGETS[@]}"; do
  base="$(dir_for "$t")"
  case "$done_dirs" in *" $base "*) continue ;; esac
  done_dirs="$done_dirs$base "
  dest="$base/$NAME"

  if [ "$ACTION" = "uninstall" ]; then
    if [ -e "$dest" ] || [ -L "$dest" ]; then rm -rf "$dest"; echo "removed  $dest"; fi
    continue
  fi

  mkdir -p "$base"
  if [ -e "$dest" ] || [ -L "$dest" ]; then
    if [ -L "$dest" ] && [ "$(readlink "$dest")" = "$SRC" ]; then
      echo "ok       $dest (already linked)"; continue
    fi
    rm -rf "$dest"
  fi
  if [ "$MODE" = "link" ]; then ln -s "$SRC" "$dest"; else cp -R "$SRC" "$dest"; fi
  echo "$MODE     $dest"
done

if [ "$ACTION" = "install" ]; then
  echo
  echo "Next: save your SerpApi key (see README, 'Set up your key'), then run:"
  echo "  python3 $(dir_for "${TARGETS[0]}")/$NAME/scripts/scholar_search.py quota"
fi
