"""Local skill lookup for Detroit Health Policy Copilot."""

import re
from pathlib import Path


_SKILLS_DIR = Path(__file__).resolve().parent / "skills"


def _load_skill_index():
    index = []
    if not _SKILLS_DIR.exists():
        return index

    for skill_dir in sorted(_SKILLS_DIR.iterdir()):
        skill_file = skill_dir / "SKILL.md"
        if not skill_file.exists():
            continue

        content = skill_file.read_text(encoding="utf-8")
        frontmatter = re.match(r"^---\s*\n(.*?)\n---\s*\n", content, re.DOTALL)
        if not frontmatter:
            continue

        name = ""
        description = ""
        keywords = ""
        for line in frontmatter.group(1).splitlines():
            if line.startswith("name:"):
                name = line.split(":", 1)[1].strip()
            elif line.startswith("description:"):
                description = line.split(":", 1)[1].strip()
            elif line.startswith("keywords:"):
                keywords = line.split(":", 1)[1].strip()

        index.append(
            {
                "name": name,
                "description": description,
                "keywords": keywords,
                "path": str(skill_file),
            }
        )

    return index


def list_skills() -> str:
    """List available skill files for Detroit health data reasoning."""
    skills = _load_skill_index()
    if not skills:
        return "No skills are available."

    lines = ["Available Detroit health skills:"]
    for skill in skills:
        lines.append("- %s: %s" % (skill["name"], skill["description"]))
        lines.append("  Keywords: %s" % skill["keywords"])

    return "\n".join(lines)


def lookup_skill(query: str) -> str:
    """Find and return the most relevant skill file.

    Always use this first when you need source-specific query guidance.
    """
    skills = _load_skill_index()
    if not skills:
        return "No skills are available."

    query_text = query.lower().strip()
    words = set(query_text.split())

    scored = []
    for skill in skills:
        score = 0
        searchable = (skill["name"] + " " + skill["description"] + " " + skill["keywords"]).lower()

        for w in words:
            if w in searchable:
                score += 3
            for token in searchable.replace(",", " ").split():
                if w in token or token in w:
                    score += 1
                    break

        if score > 0:
            scored.append((score, skill))

    if not scored:
        return list_skills()

    scored.sort(key=lambda item: item[0], reverse=True)
    top = scored[0][1]
    body = Path(top["path"]).read_text(encoding="utf-8")

    related = [entry[1]["name"] for entry in scored[1:3]]
    if related:
        body += "\n\n---\nRelated skills: %s" % ", ".join(related)

    return body


SKILL_TOOLS = [lookup_skill, list_skills]
