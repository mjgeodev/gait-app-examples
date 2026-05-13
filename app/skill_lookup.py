"""
Skill Lookup Tool — allows the agent to search and read its own skill files.

The agent calls this tool to find the right procedure for handling a user's
request. Skills are stored as SKILL.md files in app/skills/<name>/ directories.

Each skill file has YAML frontmatter with keywords and a markdown body with
the full procedure (service URLs, layer IDs, parameters, examples, interpretation).
"""

import os
import re
from pathlib import Path

# ── Skills directory ───────────────────────────────────────────────────────
_SKILLS_DIR = Path(__file__).resolve().parent / "skills"


def _load_skill_index() -> list[dict]:
    """Scan all SKILL.md files and extract frontmatter for keyword matching."""
    index = []
    if not _SKILLS_DIR.exists():
        return index

    for skill_dir in sorted(_SKILLS_DIR.iterdir()):
        skill_file = skill_dir / "SKILL.md"
        if not skill_file.exists():
            continue

        text = skill_file.read_text(encoding="utf-8")

        # Parse YAML frontmatter
        fm_match = re.match(r"^---\s*\n(.*?)\n---\s*\n", text, re.DOTALL)
        if not fm_match:
            continue

        fm_text = fm_match.group(1)
        name = ""
        description = ""
        keywords = ""
        for line in fm_text.splitlines():
            if line.startswith("name:"):
                name = line.split(":", 1)[1].strip()
            elif line.startswith("description:"):
                description = line.split(":", 1)[1].strip()
            elif line.startswith("keywords:"):
                keywords = line.split(":", 1)[1].strip()

        index.append({
            "name": name,
            "folder": skill_dir.name,
            "description": description,
            "keywords": keywords,
            "path": str(skill_file),
        })

    return index


def lookup_skill(query: str) -> str:
    """Search available skills by keyword and return the matching skill's full instructions.

    Call this tool when you need to know HOW to query a specific type of weather data.
    It searches through skill files by matching your query against skill keywords and
    descriptions, then returns the full skill procedure (service URLs, layer IDs,
    required parameters, examples, and interpretation guidance).

    ALWAYS call this tool BEFORE making a query_noaa_mapserver call if you are
    unsure about the correct service URL, layer ID, or required parameters
    (especially buffer_miles).

    Example queries:
    - "temperature" → returns the current-temperature skill
    - "severe weather" → returns the severe-weather skill
    - "flood river" → returns the river-water skill
    - "fire" → returns the fire-weather skill
    - "drought" → returns the drought skill
    - "snow winter" → returns the winter-weather skill
    - "warnings alerts" → returns the watches-warnings skill
    - "rain precipitation" → returns the precipitation-forecast skill
    - "aviation flight" → returns the aviation-weather skill
    - "climate outlook" → returns the climate-outlook skill

    Args:
        query: Natural language search terms describing what you want to do.
            Can be keywords like "temperature", "flood", "fire", "tornado",
            or a phrase like "current weather conditions".

    Returns:
        The full skill file content (markdown with procedure, examples, and parameters),
        or a list of available skills if no match is found.
    """
    index = _load_skill_index()
    if not index:
        return "No skills found. Skills directory is empty."

    query_lower = query.lower()
    query_words = set(query_lower.split())

    # Score each skill by keyword/description match
    scored = []
    for entry in index:
        score = 0
        searchable = (entry["keywords"] + " " + entry["description"] + " " + entry["name"]).lower()
        searchable_words = set(searchable.replace(",", " ").split())

        # Word overlap scoring
        for word in query_words:
            # Exact word match in keywords
            if word in searchable:
                score += 3
            # Partial match (substring)
            for sw in searchable_words:
                if word in sw or sw in word:
                    score += 1
                    break

        if score > 0:
            scored.append((score, entry))

    # Sort by score descending
    scored.sort(key=lambda x: -x[0])

    if not scored:
        # No match — return skill catalog
        catalog = "No skill matched your query. Available skills:\n\n"
        for entry in index:
            catalog += f"- **{entry['name']}**: {entry['description']}\n"
            catalog += f"  Keywords: {entry['keywords']}\n\n"
        return catalog

    # Return the best match's full content
    best = scored[0][1]
    content = Path(best["path"]).read_text(encoding="utf-8")

    # If there are other close matches, mention them
    result = content
    if len(scored) > 1:
        others = [s[1]["name"] for s in scored[1:3]]
        result += f"\n\n---\nRelated skills: {', '.join(others)}"

    return result


def list_skills() -> str:
    """List all available skills with their names, descriptions, and keywords.

    Call this tool to see what weather/data skills are available before deciding
    which one to look up in detail.

    Returns:
        A formatted list of all available skills.
    """
    index = _load_skill_index()
    if not index:
        return "No skills found. Skills directory is empty."

    lines = ["Available skills:\n"]
    for entry in index:
        lines.append(f"**{entry['name']}** — {entry['description']}")
        lines.append(f"  Keywords: {entry['keywords']}")
        lines.append("")

    return "\n".join(lines)


# ── Exported tool list ─────────────────────────────────────────────────────
SKILL_TOOLS = [lookup_skill, list_skills]
