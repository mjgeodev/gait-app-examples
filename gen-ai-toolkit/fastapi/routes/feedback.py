# -*- coding: utf-8 -*-
"""Feedback CRUD endpoints, including KB-scoped (``/{kb_name}/feedback``) and global (``/feedback``) routes."""

from __future__ import annotations

import logging

from auth import verify_arcgis_token
from deps import get_feedback_manager, get_logger
from fastapi import APIRouter, Depends, HTTPException, status
from models import RequestFeedback, ResponseFeedback, ResponseFeedbackList

from gait import Feedback, FeedbackManager, ResponseMessage

router = APIRouter(tags=["Feedback"])


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------

@router.post(
    "/{kb_name}/feedback",
    response_model=ResponseFeedback,
    description="Add a new feedback entry",
    summary="Add a new feedback entry",
    operation_id="post_feedback",
)
async def post_feedback(
    kb_name: str,
    request_feedback: RequestFeedback,
    feedback_manager: FeedbackManager = Depends(get_feedback_manager),
    logger: logging.Logger = Depends(get_logger),
    token: str = Depends(verify_arcgis_token),
) -> ResponseFeedback:
    try:
        feedback = Feedback(
            kb_name=kb_name,
            prompt=request_feedback.prompt,
            response=request_feedback.response,
            feedback_comment=request_feedback.feedback_comment,
        )
        await feedback_manager.add_feedback(feedback)
        logger.info(f"Added feedback {feedback.feedback_id}")
        return ResponseFeedback(
            message=f"Feedback {feedback.feedback_id} created successfully",
            feedback=feedback,
        )
    except Exception as e:
        logger.error(f"Failed to add feedback: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error",
        )


@router.get(
    "/{kb_name}/feedback",
    response_model=ResponseFeedbackList,
    description="List all feedbacks for a knowledge base",
    summary="List all feedbacks for a knowledge base",
    operation_id="get_feedback_by_kb",
)
async def get_feedback_by_kb(
    kb_name: str,
    feedback_manager: FeedbackManager = Depends(get_feedback_manager),
    logger: logging.Logger = Depends(get_logger),
    token: str = Depends(verify_arcgis_token),
) -> ResponseFeedbackList:
    try:
        feedbacks = await feedback_manager.list_all_feedbacks(kb_name=kb_name)
        message = f"Retrieved {len(feedbacks)} feedback entries for '{kb_name}'"
        logger.info(message)
        return ResponseFeedbackList(message=message, feedbacks=feedbacks)
    except Exception as e:
        logger.error(f"Failed to list feedbacks: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error",
        )


@router.get(
    "/feedback",
    response_model=ResponseFeedbackList,
    description="List all feedbacks",
    summary="List all feedbacks",
    operation_id="get_feedback",
)
async def get_feedback(
    feedback_manager: FeedbackManager = Depends(get_feedback_manager),
    logger: logging.Logger = Depends(get_logger),
    token: str = Depends(verify_arcgis_token),
) -> ResponseFeedbackList:
    try:
        feedbacks = await feedback_manager.list_all_feedbacks()
        message = f"Retrieved {len(feedbacks)} feedback entries"
        logger.info(message)
        return ResponseFeedbackList(message=message, feedbacks=feedbacks)
    except Exception as e:
        logger.error(f"Failed to list feedbacks: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error",
        )


@router.get(
    "/feedback/{feedback_id}",
    response_model=ResponseFeedback,
    description="Get a specific feedback entry by ID",
    summary="Get a specific feedback entry by ID",
    operation_id="get_feedback_by_id",
)
async def get_feedback_by_id(
    feedback_id: str,
    feedback_manager: FeedbackManager = Depends(get_feedback_manager),
    logger: logging.Logger = Depends(get_logger),
    token: str = Depends(verify_arcgis_token),
) -> ResponseFeedback:
    try:
        feedback = await feedback_manager.get_feedback(feedback_id)
        if feedback is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Feedback {feedback_id} not found",
            )
        return ResponseFeedback(
            message=f"Retrieved feedback {feedback_id}",
            feedback=feedback,
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get feedback {feedback_id}: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error",
        )


@router.patch(
    "/feedback/{feedback_id}",
    response_model=ResponseFeedback,
    description="Update feedback entry",
    summary="Update feedback entry",
    operation_id="patch_feedback",
)
async def patch_feedback(
    feedback_id: str,
    request_feedback: RequestFeedback,
    feedback_manager: FeedbackManager = Depends(get_feedback_manager),
    logger: logging.Logger = Depends(get_logger),
    token: str = Depends(verify_arcgis_token),
) -> ResponseFeedback:
    try:
        feedback = await feedback_manager.get_feedback(feedback_id)
        if feedback is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Feedback {feedback_id} not found",
            )

        updated_feedback = Feedback(
            feedback_id=feedback_id,
            feedback_dt=feedback.feedback_dt,
            kb_name=feedback.kb_name,
            prompt=request_feedback.prompt,
            response=request_feedback.response,
            feedback_comment=request_feedback.feedback_comment,
        )

        await feedback_manager.delete_feedback(feedback_id)
        await feedback_manager.add_feedback(updated_feedback)
        logger.info(f"Updated feedback {feedback_id}")

        return ResponseFeedback(
            message=f"Feedback {feedback_id} updated successfully",
            feedback=updated_feedback,
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to update feedback {feedback_id}: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error",
        )


@router.delete(
    "/feedback/{feedback_id}",
    response_model=ResponseMessage,
    description="Permanently delete a feedback entry",
    summary="Permanently delete a feedback entry",
    operation_id="delete_feedback",
)
async def delete_feedback(
    feedback_id: str,
    feedback_manager: FeedbackManager = Depends(get_feedback_manager),
    logger: logging.Logger = Depends(get_logger),
    token: str = Depends(verify_arcgis_token),
) -> ResponseMessage:
    try:
        feedback = await feedback_manager.get_feedback(feedback_id)
        if feedback is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Feedback {feedback_id} not found",
            )

        await feedback_manager.delete_feedback(feedback_id)
        logger.info(f"Deleted feedback {feedback_id}")
        return ResponseMessage(message=f"Feedback {feedback_id} deleted successfully")
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to delete feedback {feedback_id}: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error",
        )
