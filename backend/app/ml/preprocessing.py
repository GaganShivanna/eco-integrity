"""Input preprocessing shared by the real model and the heuristic fallback.

Only depends on Pillow + numpy so it works in the lightweight install.
"""

from __future__ import annotations

import io
import re
from dataclasses import dataclass

import numpy as np
from PIL import Image

# A small, human-readable colour palette used by both the heuristic fraud check and
# the caption generator.
_PALETTE: dict[str, tuple[int, int, int]] = {
    "black": (20, 20, 20),
    "white": (240, 240, 240),
    "gray": (128, 128, 128),
    "red": (200, 40, 40),
    "orange": (230, 140, 30),
    "yellow": (235, 220, 60),
    "green": (50, 170, 80),
    "blue": (50, 90, 200),
    "purple": (130, 70, 180),
    "pink": (230, 130, 180),
    "brown": (120, 80, 50),
    "beige": (220, 200, 160),
}

_WORD_RE = re.compile(r"[a-z][a-z'-]+")


@dataclass(frozen=True)
class ImageFeatures:
    array: np.ndarray              # float32 HxWx3 in [0,1], resized for the model
    dominant_color: str
    brightness: float              # 0..1
    is_colorful: bool
    width: int
    height: int


# Neutral palette entries belong to backgrounds/shadows, not the product's colour.
_NEUTRAL = {"black", "white", "gray"}


def load_image(data: bytes, image_size: int = 224) -> ImageFeatures:
    """Decode raw image bytes into model-ready tensor + interpretable features."""
    img = Image.open(io.BytesIO(data)).convert("RGB")
    width, height = img.size

    resized = img.resize((image_size, image_size), Image.BILINEAR)
    arr = np.asarray(resized, dtype=np.float32) / 255.0

    # Downsample for cheap, stable colour statistics.
    small = np.asarray(img.resize((64, 64), Image.BILINEAR), dtype=np.float32)
    px = small.reshape(-1, 3)
    chan_max = px.max(axis=1)
    chan_min = px.min(axis=1)
    sat = chan_max - chan_min                      # 0..255 colourfulness per pixel
    brightness = float(px.mean() / 255.0)

    # Pixels that are clearly chromatic (saturated, not too dark) describe the product;
    # neutral wall/floor/shadow pixels are ignored so the average isn't washed out.
    chroma_mask = (sat > 38) & (chan_max > 45)
    colorful_ratio = float(chroma_mask.mean())

    if colorful_ratio > 0.04:
        dominant_color = _dominant_chromatic(px[chroma_mask])
    else:
        dominant_color = _nearest_color(px.mean(axis=0))

    return ImageFeatures(
        array=arr,
        dominant_color=dominant_color,
        brightness=brightness,
        is_colorful=colorful_ratio > 0.06,
        width=width,
        height=height,
    )


def _nearest_color(rgb: np.ndarray, names: list[str] | None = None) -> str:
    palette = names if names is not None else list(_PALETTE.keys())
    best, best_dist = "gray", float("inf")
    for name in palette:
        ref = np.asarray(_PALETTE[name], dtype=np.float32)
        dist = float(np.sum((rgb - ref) ** 2))
        if dist < best_dist:
            best, best_dist = name, dist
    return best


def _dominant_chromatic(pixels: np.ndarray) -> str:
    """Most common non-neutral palette colour among the product's chromatic pixels."""
    names = [n for n in _PALETTE if n not in _NEUTRAL]
    refs = np.asarray([_PALETTE[n] for n in names], dtype=np.float32)  # (K, 3)
    # Squared distance from every chroma pixel to every chromatic palette colour.
    dists = ((pixels[:, None, :] - refs[None, :, :]) ** 2).sum(axis=2)  # (N, K)
    votes = np.bincount(dists.argmin(axis=1), minlength=len(names))
    return names[int(votes.argmax())]


def clean_text(title: str, description: str) -> str:
    """Join + normalise the listing's textual fields."""
    parts = [p.strip() for p in (title, description) if p and p.strip()]
    text = ". ".join(parts)
    return re.sub(r"\s+", " ", text).strip()


def tokenize(text: str) -> list[str]:
    return _WORD_RE.findall(text.lower())


def color_words(text: str) -> set[str]:
    tokens = set(tokenize(text))
    return tokens & set(_PALETTE.keys())
