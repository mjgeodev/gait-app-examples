"""Base response message model for FastAPI endpoints."""

from pydantic import BaseModel


class ResponseMessage(BaseModel):
    """Base class for a response message model.

    :param message: The response message.
    :type message: str
    """
    message: str

    class Config:
        slots = True
        frozen = True
