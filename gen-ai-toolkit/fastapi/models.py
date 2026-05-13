# -*- coding: utf-8 -*-
"""Shared Pydantic request/response models for the GAIT FastAPI application."""

from __future__ import annotations

from typing import Any, List, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator

from gait import (
    FEL0,
    FEL1,
    FEL2,
    Feedback,
    Layer,
    Layers,
    ResponseMessage,
    Route,
    TaskStatus,
    TextMeta,
)

# ---------------------------------------------------------------------------
# Settings
# ---------------------------------------------------------------------------

class AuthPortal(BaseModel):
    """A portal URL paired with an optional required group ID."""
    portal_url: str
    group_id: str | None = None

    @field_validator("portal_url")
    @classmethod
    def _normalize_url(cls, v: str) -> str:
        v = v.strip().rstrip("/")
        if not v:
            raise ValueError("portal_url must not be empty")
        return v


class Settings(BaseModel):
    """Application settings loaded from environment and settings.json."""
    title: str | None = None
    version: str | None = None
    llm_model_name: str | None = None
    emb_model_name: str | None = None
    num_fel0: int | None = None
    num_fel1: int | None = None
    num_fel2: int | None = None
    disable_auth: bool | None = None
    auth_portals: list[AuthPortal] = Field(default_factory=list)
    feedback_provider: str = "sqlite"
    feedback_kwargs: dict[str, Any] = Field(default_factory=dict)

    model_config = ConfigDict(frozen=True)


class ResponseHealth(ResponseMessage):
    """Health check response with UTC timestamp."""
    datetime: str


# ---------------------------------------------------------------------------
# Prepare
# ---------------------------------------------------------------------------

class RequestPrepare(BaseModel):
    """Prepare request model.

    :param layers: List of layers to prepare.
    :param max_samples: Maximum number of samples to prepare.
    :param gen_full_meta: Generate metadata, examples, and embeddings.
    """
    layers: List[Layer]
    max_samples: int
    gen_full_meta: bool


# ---------------------------------------------------------------------------
# Metadata / Layers
# ---------------------------------------------------------------------------

class Metadata(BaseModel):
    """Base model for metadata containing layers configuration.

    :param layers: The Layers instance containing layer definitions
    """
    layers: Layers


class RequestMetadata(Metadata):
    """Request model for metadata operations."""
    pass


class ResponseMetadata(Metadata):
    """Response model for metadata operations."""
    pass


class ResponseLayers(ResponseMessage):
    """Response model for the /layers endpoint.

    :param layers: List of available layer names
    """
    layers: List[str]


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------

class ResponseRoutes(BaseModel):
    """Response model containing routes configuration.

    :param routes: List of semantic routes defining intents and utterances
    """
    routes: List[Route]


class RequestRoutes(BaseModel):
    """Request model for saving routes.

    :param routes: List of routes to save
    """
    routes: List[Route]


# ---------------------------------------------------------------------------
# FEL Items
# ---------------------------------------------------------------------------

class FELItem(BaseModel):
    """Base class for FEL (Find Existing Location) items.

    :param text: The input text query for geospatial processing
    """
    text: str


class FEL0Item(FELItem, FEL0):
    """FEL0 item combining base FEL functionality with FEL0 capabilities."""

    @staticmethod
    def from_text_meta(tm: TextMeta) -> "FEL0Item":
        """Create a FEL0Item from a TextMeta instance."""
        return FEL0Item(text=tm.text, layer1=tm.meta.layer1, layer2=tm.meta.layer2)

    def to_text_meta(self) -> TextMeta:
        """Convert this FEL0Item to a TextMeta instance."""
        return TextMeta(text=self.text, meta=FEL0(layer1=self.layer1, layer2=self.layer2))


class FEL1Item(FELItem, FEL1):
    """FEL1 item combining base FEL functionality with FEL1 capabilities."""

    @staticmethod
    def from_text_meta(tm: TextMeta) -> "FEL1Item":
        """Create a FEL1Item from a TextMeta instance."""
        return FEL1Item(text=tm.text, layer=tm.meta.layer, where=tm.meta.where)

    def to_text_meta(self) -> TextMeta:
        """Convert this FEL1Item to a TextMeta instance."""
        return TextMeta(text=self.text, meta=FEL1(layer=self.layer, where=self.where))


class FEL2Item(FELItem, FEL2):
    """FEL2 item combining base FEL functionality with FEL2 capabilities."""

    @staticmethod
    def from_text_meta(tm: TextMeta) -> "FEL2Item":
        """Create a FEL2Item from a TextMeta instance."""
        return FEL2Item(
            text=tm.text,
            layer1=tm.meta.layer1, where1=tm.meta.where1,
            layer2=tm.meta.layer2, where2=tm.meta.where2,
            relation=tm.meta.relation, distance=tm.meta.distance, unit=tm.meta.unit,
        )

    def to_text_meta(self) -> TextMeta:
        """Convert this FEL2Item to a TextMeta instance."""
        return TextMeta(text=self.text, meta=FEL2(
            layer1=self.layer1, where1=self.where1,
            layer2=self.layer2, where2=self.where2,
            relation=self.relation, distance=self.distance, unit=self.unit,
        ))


# ---------------------------------------------------------------------------
# FEL Item Collections
# ---------------------------------------------------------------------------

class FEL0Items(BaseModel):
    """Collection of FEL0 line items.

    :param fel0: List of FEL0 line items
    """
    fel0: List[FEL0Item]


class RequestFEL0Items(FEL0Items):
    """Request model for FEL0 items."""
    pass


class ResponseFEL0Items(FEL0Items):
    """Response model for FEL0 items."""
    pass


class FEL1Items(BaseModel):
    """Collection of FEL1 line items.

    :param fel1: List of FEL1 line items
    """
    fel1: List[FEL1Item]


class RequestFEL1Items(FEL1Items):
    """Request model for FEL1 items."""
    pass


class ResponseFEL1Items(FEL1Items):
    """Response model for FEL1 items."""
    pass


class FEL2Items(BaseModel):
    """Collection of FEL2 line items.

    :param fel2: List of FEL2 line items
    """
    fel2: List[FEL2Item]


class RequestFEL2Items(FEL2Items):
    """Request model for FEL2 items."""
    pass


class ResponseFEL2Items(FEL2Items):
    """Response model for FEL2 items."""
    pass


# ---------------------------------------------------------------------------
# Chat
# ---------------------------------------------------------------------------

class GetChatResponse(BaseModel):
    """Response model for the chat response."""
    content: dict[str, Any] = Field(..., description="The chat response content")
    headers: dict[str, Any] = Field(..., description="The chat response headers")


# ---------------------------------------------------------------------------
# Feedback
# ---------------------------------------------------------------------------

class RequestFeedback(BaseModel):
    """Request model for creating or updating feedback.

    :param prompt: Feedback prompt content
    :param response: Response from prompt
    :param feedback_comment: Optional comment on the feedback
    """
    prompt: str
    response: dict[str, Any] = Field(default_factory=dict)
    feedback_comment: Optional[str] = None


class ResponseFeedback(ResponseMessage):
    """Response model for feedback operations.

    :param feedback: The Feedback instance
    """
    feedback: Feedback


class ResponseFeedbackList(ResponseMessage):
    """Response model for listing feedbacks.

    :param feedbacks: List of Feedback instances
    """
    feedbacks: List[Feedback]


# ---------------------------------------------------------------------------
# Summary Statistics
# ---------------------------------------------------------------------------

class ResponseSummStat(ResponseMessage):
    head: list[str] = Field(default_factory=list)
    body: list[list[Any]] = Field(default_factory=list)


# ---------------------------------------------------------------------------
# Background Tasks
# ---------------------------------------------------------------------------

class ResponseTaskCreated(ResponseMessage):
    """Response when a background task is created."""
    task_id: str
    status: TaskStatus
    poll_url: str
