"""Shared pytest fixtures."""

from __future__ import annotations

import io
import os

# Pin the TTS engine to the dependency-free tone synthesizer so tests are fast and
# deterministic regardless of host (real `say`/`espeak` audio is validated separately).
os.environ.setdefault("ECO_TTS_BACKEND", "tone")

import pytest
from PIL import Image


def _make_image(color: tuple[int, int, int]) -> bytes:
    img = Image.new("RGB", (256, 256), color)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


@pytest.fixture
def red_image() -> bytes:
    return _make_image((200, 30, 30))


@pytest.fixture
def blue_image() -> bytes:
    return _make_image((40, 70, 200))
