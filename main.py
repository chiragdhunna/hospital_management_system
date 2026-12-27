"""Lets `uvicorn main:app` and `fastapi dev` work from the project root."""

from app.main import app

__all__ = ["app"]
