#!/usr/bin/env sh
set -eu

skill_name="create-digital-human-video"
script_dir=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd -P)
repo_root=$(CDPATH= cd -- "$script_dir/.." && pwd -P)
skill_src="$repo_root/skills/$skill_name"
skills_dir="${CODEX_SKILLS_DIR:-${AGENTS_HOME:-${HOME}/.agents}/skills}"
target="$skills_dir/$skill_name"
mode="link"
replace="false"

usage() {
  cat <<USAGE
Usage: scripts/install-skill.sh [--copy] [--replace]

Installs the VirtualMan Codex Skill into:
  $target

Options:
  --copy      Copy the Skill instead of creating a symlink.
  --replace   Move an existing target aside before installing.
  -h, --help  Show this help.

Environment:
  CODEX_SKILLS_DIR  Override the final Codex skills directory.
  AGENTS_HOME       Override the Codex agents home; defaults to ~/.agents.
USAGE
}

while [ "$#" -gt 0 ]; do
  case "$1" in
    --copy)
      mode="copy"
      ;;
    --replace)
      replace="true"
      ;;
    -h|--help)
      usage
      exit 0
      ;;
    *)
      echo "unknown option: $1" >&2
      usage >&2
      exit 2
      ;;
  esac
  shift
done

if [ ! -f "$skill_src/SKILL.md" ]; then
  echo "Skill source not found: $skill_src" >&2
  exit 1
fi

mkdir -p "$skills_dir"

if [ -L "$target" ]; then
  linked_to=$(readlink "$target")
  if [ "$linked_to" = "$skill_src" ]; then
    echo "Skill already installed: $target -> $skill_src"
    exit 0
  fi
fi

if [ -e "$target" ] || [ -L "$target" ]; then
  if [ "$replace" != "true" ]; then
    echo "Target already exists: $target" >&2
    echo "Run with --replace to move it aside first." >&2
    exit 1
  fi
  backup="$target.backup.$(date +%Y%m%d%H%M%S)"
  mv "$target" "$backup"
  echo "Moved existing target to: $backup"
fi

if [ "$mode" = "copy" ]; then
  cp -R "$skill_src" "$target"
  echo "Skill copied to: $target"
else
  ln -s "$skill_src" "$target"
  echo "Skill linked to: $target"
fi

echo "Restart Codex, then invoke: \$create-digital-human-video"
