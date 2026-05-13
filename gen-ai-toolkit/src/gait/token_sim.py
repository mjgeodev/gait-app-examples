"""
FastAPI application to simulate token generation for testing TokenManagerURL.

This module provides a simple token generation endpoint that returns a unique token
with an expiration time of 1 hour from now.
"""

import click
import uuid
from datetime import datetime, timedelta

from fastapi import FastAPI, Header
from pydantic import BaseModel

app = FastAPI(title="Token Simulator", description="Simulates token generation API")


class TokenResponse(BaseModel):
    """Token response model matching TokenManagerURL expectations."""

    token: str
    exp: int


def _generate_token() -> TokenResponse:
    """Generate a simulated token with 1-hour expiration.

    :return: TokenResponse with unique token and Unix timestamp expiration
    """
    # Generate unique token
    token = str(uuid.uuid4())

    # Calculate expiration: now + 1 hour
    exp_datetime = datetime.now() + timedelta(hours=1)
    exp_timestamp = int(exp_datetime.timestamp())

    return TokenResponse(token=f"mgr-{token}", exp=exp_timestamp)


@app.post("/token")
def generate_token_post(
        api_key: str = Header(None),
) -> TokenResponse:
    return _generate_token()


@app.get("/token")
def generate_token_get(
        api_key: str = Header(None),
) -> TokenResponse:
    return _generate_token()


@app.get("/health")
def health_check() -> dict:
    """Health check endpoint.

    :return: Status message
    """
    return {"status": "ok"}


@click.command()
@click.option("--host", default="0.0.0.0", help="The FastAPI host. Default=0.0.0.0")
@click.option("--port", default=8001, help="The FastAPI port. Default=8001")
def main(
        host,
        port,
) -> None:
    import uvicorn

    uvicorn.run(app, host=host, port=port)


if __name__ == "__main__":
    main()
