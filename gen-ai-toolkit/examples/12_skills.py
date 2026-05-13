#!/usr/bin/env python
"""
Loading and Inspecting Skills

Demonstrates how to load a Skills collection from a knowledge-base path
and inspect individual skill metadata. Skills are modular instruction sets
(SKILL.md files with YAML frontmatter and mustache templates) that define
agent behavior.

Usage:
    Set KB_PATH to your knowledge-base directory, then run:
    python 12_skills.py

Environment Variables:
    KB_PATH: Path to a knowledge-base folder containing a skills/ directory.
             Defaults to ~/Documents/ArcGIS/Projects/NorthSea.
"""
import os

from gait import Skills


def main() -> None:
    kb_path = os.environ.get("KB_PATH", "~/Documents/ArcGIS/Projects/NorthSea")
    skills = Skills.load(kb_path)

    # List all available skill names.
    for name in skills.names:
        print(name)

    # Load a single skill and display its YAML frontmatter.
    skill = skills["FELLLM0"]
    print(skill.frontmatter)


if __name__ == "__main__":
    main()
