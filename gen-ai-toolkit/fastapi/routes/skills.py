# -*- coding: utf-8 -*-
"""Skills CRUD endpoints, scoped to ``/{kb_name}/``."""

import asyncio
from typing import Any

from auth import verify_arcgis_token
from fastapi import APIRouter, Depends, HTTPException, status
from get_kb_entry import get_kb_entry
from pydantic import BaseModel, Field

from gait import KBEntry, ResponseMessage, Skill

router = APIRouter(tags=["Skills"])


# ---------------------------------------------------------------------------
# Request / Response models
# ---------------------------------------------------------------------------


class SkillModel(BaseModel):
    """Pydantic model representing a Skill's content.

    :param frontmatter: YAML frontmatter key/value pairs.
    :param body: Markdown body of the SKILL.md file.
    """

    frontmatter: dict[str, Any] = Field(default_factory=dict)
    body: str = ""


class PatchSkillModel(BaseModel):
    """Pydantic model for partial skill updates.

    :param frontmatter: YAML frontmatter key/value pairs (optional).
    :param body: Markdown body of the SKILL.md file (optional).
    """

    frontmatter: dict[str, Any] | None = None
    body: str | None = None


class SkillSummary(BaseModel):
    """Lightweight skill summary for list views.

    :param name: Skill folder name.
    :param description: Description from the frontmatter, or empty string.
    """

    name: str
    description: str = ""


class ResponseSkillList(BaseModel):
    """Response listing skills with summary metadata.

    :param skills: List of skill summaries.
    """

    skills: list[SkillSummary]


class ResponseSkill(SkillModel):
    """Response model for a single skill, including its name.

    :param name: Skill folder name.
    """

    name: str


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------


@router.get(
    "/{kb_name}/skills",
    response_model=ResponseSkillList,
    description="List available skills with summary metadata",
    summary="List skills",
    operation_id="get_skills",
)
async def get_skills(
    kb_entry: KBEntry = Depends(get_kb_entry),
    token: str = Depends(verify_arcgis_token),
) -> ResponseSkillList:
    def _load_summaries(skills_obj):
        summaries = []
        for name in skills_obj.names:
            try:
                skill = skills_obj[name]
                desc = skill.frontmatter.get("description", "")
            except (FileNotFoundError, KeyError, ValueError):
                continue
            summaries.append(SkillSummary(name=name, description=desc))
        return summaries

    summaries = await asyncio.to_thread(_load_summaries, kb_entry.kbase.skills)
    return ResponseSkillList(skills=summaries)


@router.get(
    "/{kb_name}/skills/{skill_name}",
    response_model=ResponseSkill,
    description="Get a skill by name",
    summary="Get a skill",
    operation_id="get_skill",
)
async def get_skill(
    skill_name: str,
    kb_entry: KBEntry = Depends(get_kb_entry),
    token: str = Depends(verify_arcgis_token),
) -> ResponseSkill:
    def _load(skills, name):
        return skills[name]

    try:
        skill = await asyncio.to_thread(_load, kb_entry.kbase.skills, skill_name)
    except (FileNotFoundError, KeyError) as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e),
        ) from e
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(e),
        ) from e
    return ResponseSkill(
        name=skill.name,
        frontmatter=skill.frontmatter,
        body=skill.body,
    )


@router.put(
    "/{kb_name}/skills/{skill_name}",
    response_model=ResponseMessage,
    description="Create or update a skill",
    summary="Create or update a skill",
    operation_id="put_skill",
)
async def put_skill(
    skill_name: str,
    body: SkillModel,
    kb_entry: KBEntry = Depends(get_kb_entry),
    token: str = Depends(verify_arcgis_token),
) -> ResponseMessage:
    skill = Skill(
        name=skill_name,
        frontmatter=body.frontmatter,
        body=body.body,
    )

    def _save(skills, name, sk):
        skills[name] = sk

    try:
        await asyncio.to_thread(_save, kb_entry.kbase.skills, skill_name, skill)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(e),
        ) from e
    return ResponseMessage(message=f"Saved skill '{skill_name}'")


@router.patch(
    "/{kb_name}/skills/{skill_name}",
    response_model=ResponseMessage,
    description="Partially update a skill",
    summary="Partially update a skill",
    operation_id="patch_skill",
)
async def patch_skill(
    skill_name: str,
    body: PatchSkillModel,
    kb_entry: KBEntry = Depends(get_kb_entry),
    token: str = Depends(verify_arcgis_token),
) -> ResponseMessage:
    def _load(skills, name):
        return skills[name]

    try:
        existing = await asyncio.to_thread(_load, kb_entry.kbase.skills, skill_name)
    except (FileNotFoundError, KeyError) as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e),
        ) from e
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(e),
        ) from e

    updated = Skill(
        name=skill_name,
        frontmatter=body.frontmatter if body.frontmatter is not None else existing.frontmatter,
        body=body.body if body.body is not None else existing.body,
    )

    def _save(skills, name, sk):
        skills[name] = sk

    try:
        await asyncio.to_thread(_save, kb_entry.kbase.skills, skill_name, updated)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(e),
        ) from e
    return ResponseMessage(message=f"Updated skill '{skill_name}'")


@router.delete(
    "/{kb_name}/skills/{skill_name}",
    response_model=ResponseMessage,
    description="Delete a skill",
    summary="Delete a skill",
    operation_id="delete_skill",
)
async def delete_skill(
    skill_name: str,
    kb_entry: KBEntry = Depends(get_kb_entry),
    token: str = Depends(verify_arcgis_token),
) -> ResponseMessage:
    try:

        def _delete(skills, name):
            del skills[name]

        await asyncio.to_thread(_delete, kb_entry.kbase.skills, skill_name)
    except (FileNotFoundError, KeyError) as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e),
        ) from e
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(e),
        ) from e
    return ResponseMessage(message=f"Deleted skill '{skill_name}'")
