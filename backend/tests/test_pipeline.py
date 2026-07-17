"""End-to-end tests of the heuristic pipeline + streaming TTS (no TF required)."""

from __future__ import annotations

import io
import wave

import pytest
from fastapi.testclient import TestClient

from app.config import get_settings
from app.main import app
from app.ml.inference import InferenceService
from app.services.tts import TTSEngine


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


def test_health(client):
    body = client.get("/api/health").json()
    assert body["status"] == "ok"
    assert body["model_backend"] in {"heuristic", "dual_tower"}


def test_consistent_listing_is_legitimate(red_image):
    svc = InferenceService(get_settings())
    result = svc.analyze(red_image, "Red leather wallet", "A red wallet for everyday use")
    assert result.image_color == "red"
    assert result.similarity > get_settings().fraud_threshold
    assert "red" in result.caption.lower()


def test_mismatched_listing_is_flagged(red_image):
    svc = InferenceService(get_settings())
    # Photo is red, text insists it's blue → should look fraudulent.
    result = svc.analyze(red_image, "Blue ceramic vase", "A beautiful blue vase")
    assert result.similarity < get_settings().fraud_threshold


def test_analyze_endpoint(client, blue_image):
    resp = client.post(
        "/api/analyze",
        files={"image": ("p.png", blue_image, "image/png")},
        data={"title": "Blue sneakers", "description": "Comfortable blue running shoes"},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["verdict"] in {"legitimate", "suspicious", "fraudulent"}
    assert 0.0 <= body["fraud_score"] <= 1.0


def test_tts_stream_is_valid_wav(client):
    resp = client.get("/api/tts/stream", params={"text": "Hello there. This is a test."})
    assert resp.status_code == 200
    assert resp.headers["content-type"].startswith("audio/wav")
    assert resp.content[:4] == b"RIFF"
    assert b"WAVE" in resp.content[:16]


def test_tts_engine_synthesize_parses():
    engine = TTSEngine(get_settings())
    data = engine.synthesize("A short clip.")
    with wave.open(io.BytesIO(data), "rb") as wf:
        assert wf.getnchannels() in (1, 2)
        assert wf.getframerate() > 0
