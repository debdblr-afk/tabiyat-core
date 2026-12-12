"""Expose the stub as `stub.app:app`.

This file exists so both `uvicorn stub.app:app` and `uvicorn stub:app` work.
"""
from stub.app import app  # noqa: F401
