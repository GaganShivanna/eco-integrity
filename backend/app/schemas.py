"""Pydantic request/response schemas for the public API."""

from __future__ import annotations

from enum import Enum

from pydantic import BaseModel, Field


class Verdict(str, Enum):
    LEGITIMATE = "legitimate"
    SUSPICIOUS = "suspicious"
    FRAUDULENT = "fraudulent"


class AnalyzeResponse(BaseModel):
    """Result of cross-referencing a listing's image and text."""

    verdict: Verdict
    fraud_score: float = Field(
        ...,
        ge=0.0,
        le=1.0,
        description="0 = perfectly consistent listing, 1 = total image/text mismatch.",
    )
    similarity: float = Field(
        ...,
        ge=-1.0,
        le=1.0,
        description="Cosine similarity between image and text embeddings.",
    )
    caption: str = Field(..., description="Generated, accessibility-ready alt-text.")
    explanation: str = Field(..., description="Human-readable reason for the verdict.")
    model_backend: str = Field(
        ..., description="Which inference backend produced this result."
    )


class HealthResponse(BaseModel):
    status: str
    app: str
    version: str
    model_backend: str
    tts_backend: str
