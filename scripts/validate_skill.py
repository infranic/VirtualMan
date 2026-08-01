#!/usr/bin/env python3
"""Portable structural validation for this repository's Codex Skill."""

import re
import sys
from pathlib import Path

import yaml


def main() -> int:
    skill = Path(sys.argv[1] if len(sys.argv) > 1 else "skills/create-digital-human-video")
    skill_md = skill / "SKILL.md"
    if not skill_md.is_file():
        raise SystemExit("SKILL.md not found")
    content = skill_md.read_text(encoding="utf-8")
    match = re.match(r"^---\n(.*?)\n---", content, re.DOTALL)
    if not match:
        raise SystemExit("invalid YAML frontmatter")
    metadata = yaml.safe_load(match.group(1))
    if set(metadata) != {"name", "description"}:
        raise SystemExit("frontmatter must contain only name and description")
    name = metadata["name"]
    if not isinstance(name, str) or not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", name):
        raise SystemExit("invalid skill name")
    if len(name) > 64 or not isinstance(metadata["description"], str) or not metadata["description"].strip():
        raise SystemExit("invalid skill metadata")
    agents = yaml.safe_load((skill / "agents/openai.yaml").read_text(encoding="utf-8"))
    prompt = agents.get("interface", {}).get("default_prompt", "")
    if f"${name}" not in prompt:
        raise SystemExit("default_prompt must mention the skill name")
    print("Skill is valid!")
    return 0


if __name__ == "__main__":
    sys.exit(main())
