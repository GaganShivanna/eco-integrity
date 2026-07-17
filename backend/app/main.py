"""FastAPI entrypoint for Eco-Integrity.

Wires together the dual-tower inference service, the fraud-verdict logic, the caption
post-processor and the streaming TTS engine into a small, well-typed HTTP API.
"""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from urllib.parse import quote

from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse

from app import __version__
from app.config import get_settings
from app.ml.inference import InferenceService
from app.schemas import AnalyzeResponse, HealthResponse
from app.services import captioning, fraud
from app.services.tts import TTSEngine

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("eco-integrity")

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Build the (expensive) services once at startup.
    app.state.inference = InferenceService(settings)
    app.state.tts = TTSEngine(settings)
    logger.info(
        "Eco-Integrity ready (model=%s, tts=%s)",
        app.state.inference.backend,
        app.state.tts.backend,
    )
    yield


app = FastAPI(
    title="Eco-Integrity API",
    version=__version__,
    description="Multimodal e-commerce fraud detection & audio accessibility.",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def _analyze(request: Request, image_bytes: bytes, title: str, description: str) -> AnalyzeResponse:
    inference: InferenceService = request.app.state.inference
    result = inference.analyze(image_bytes, title, description)
    verdict, explanation = fraud.decide(
        result.similarity, settings.fraud_threshold, result.image_color
    )
    caption = captioning.to_speech_text(result.caption)
    return AnalyzeResponse(
        verdict=verdict,
        fraud_score=result.fraud_score,
        similarity=round(result.similarity, 4),
        caption=caption,
        explanation=explanation,
        model_backend=result.backend,
    )


@app.get("/api/health", response_model=HealthResponse)
async def health(request: Request) -> HealthResponse:
    return HealthResponse(
        status="ok",
        app=settings.app_name,
        version=__version__,
        model_backend=request.app.state.inference.backend,
        tts_backend=request.app.state.tts.backend,
    )


@app.post("/api/analyze", response_model=AnalyzeResponse)
async def analyze(
    request: Request,
    image: UploadFile = File(...),
    title: str = Form(""),
    description: str = Form(""),
) -> AnalyzeResponse:
    if not (image.content_type or "").startswith("image/"):
        raise HTTPException(status_code=415, detail="Uploaded file must be an image.")
    data = await image.read()
    if not data:
        raise HTTPException(status_code=400, detail="Empty image upload.")
    try:
        return _analyze(request, data, title, description)
    except Exception as exc:  # pragma: no cover
        logger.exception("Analysis failed")
        raise HTTPException(status_code=400, detail=f"Could not analyze listing: {exc}")


@app.get("/api/tts/stream")
async def tts_stream(request: Request, text: str) -> StreamingResponse:
    """Stream `text` as low-latency, async WAV chunks (audio/wav)."""
    if not text.strip():
        raise HTTPException(status_code=400, detail="Query param 'text' is required.")
    engine: TTSEngine = request.app.state.tts
    speech = captioning.to_speech_text(text)
    return StreamingResponse(
        engine.stream(speech),
        media_type="audio/wav",
        headers={"Cache-Control": "no-store", "X-TTS-Backend": engine.backend},
    )


@app.post("/api/analyze/audio")
async def analyze_audio(
    request: Request,
    image: UploadFile = File(...),
    title: str = Form(""),
    description: str = Form(""),
) -> StreamingResponse:
    """Analyze a listing and stream the caption audio, with the verdict in headers."""
    if not (image.content_type or "").startswith("image/"):
        raise HTTPException(status_code=415, detail="Uploaded file must be an image.")
    data = await image.read()
    result = _analyze(request, data, title, description)
    engine: TTSEngine = request.app.state.tts
    headers = {
        "Cache-Control": "no-store",
        "X-Verdict": result.verdict.value,
        "X-Fraud-Score": str(result.fraud_score),
        "X-Similarity": str(result.similarity),
        "X-Caption": quote(result.caption),
        "X-Model-Backend": result.model_backend,
    }
    return StreamingResponse(
        engine.stream(result.caption), media_type="audio/wav", headers=headers
    )


@app.get("/")
async def root():
    return {"app": settings.app_name, "version": __version__, "docs": "/docs"}
