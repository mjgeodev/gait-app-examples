from __future__ import annotations

from pydantic import BaseModel


class Route(BaseModel):
    """A route for the semantic router.

    :param name: The name of the route.
    :type name: str
    :param utterances: The utterances of the route.
    :type utterances: list[str]
    :param description: The description of the route.
    :type description: str | None
    :param score_threshold: The score threshold of the route.
    :type score_threshold: float | None
    """
    name: str
    utterances: list[str]
    description: str | None = None
    score_threshold: float | None = None
