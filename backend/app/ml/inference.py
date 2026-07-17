"""Inference service: cross-references image & text, scores fraud, makes a caption.

Two backends are supported behind one interface:

* ``"dual_tower"`` — the real TensorFlow 3 / KerasHub model (loaded lazily; used only
  when TF + a trained checkpoint are present).
* ``"heuristic"`` — a deterministic, dependency-light fallback so the full API and
  accessibility pipeline run anywhere (e.g. this Python 3.14 box where TF is absent).

Both produce the same :class:`InferenceResult`, so the rest of the app is agnostic to
which one is active.
"""

from __future__ import annotations

import hashlib
import logging
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from app.config import Settings
from app.ml import preprocessing as pp

logger = logging.getLogger(__name__)


@dataclass
class InferenceResult:
    similarity: float          # cosine-style image/text agreement in [-1, 1]
    fraud_score: float         # 0 = consistent, 1 = total mismatch
    caption: str
    image_color: str
    backend: str


class InferenceService:
    """Loads the best available backend once and serves predictions."""

    def __init__(self, settings: Settings):
        self.settings = settings
        self._model = None
        self.backend = "heuristic"
        self._try_load_real_model()

    # ------------------------------------------------------------------ loading
    def _try_load_real_model(self) -> None:
        ckpt = Path(self.settings.model_path)
        if not ckpt.exists():
            logger.info(
                "No checkpoint at %s; using heuristic backend.", ckpt
            )
            return
        try:
            import keras  # noqa: WPS433

            self._model = keras.models.load_model(ckpt, compile=False)
            self.backend = "dual_tower"
            logger.info("Loaded dual-tower model from %s", ckpt)
        except Exception as exc:  # pragma: no cover - environment dependent
            logger.warning(
                "Falling back to heuristic backend (could not load model: %s)", exc
            )
            self._model = None
            self.backend = "heuristic"

    # --------------------------------------------------------------- public API
    def analyze(self, image_bytes: bytes, title: str, description: str) -> InferenceResult:
        feats = pp.load_image(image_bytes, self.settings.image_size)
        text = pp.clean_text(title, description)

        if self._model is not None:
            try:
                return self._analyze_real(feats, text)
            except Exception as exc:  # pragma: no cover - safety net
                logger.warning("Real model inference failed (%s); using heuristic.", exc)

        return self._analyze_heuristic(feats, text, title)

    # ----------------------------------------------------------- real backend
    def _analyze_real(self, feats: pp.ImageFeatures, text: str) -> InferenceResult:
        import numpy as np  # noqa: WPS433

        batch_img = feats.array[None, ...]
        outputs = self._model(
            {"image": batch_img, "text": np.asarray([text])}, training=False
        )
        similarity = float(np.asarray(outputs["similarity"]).reshape(-1)[0])
        caption = self._decode_caption(outputs["fused_context"], feats, text)
        return InferenceResult(
            similarity=similarity,
            fraud_score=_similarity_to_fraud(similarity),
            caption=caption,
            image_color=feats.dominant_color,
            backend="dual_tower",
        )

    def _decode_caption(self, fused_context, feats, text) -> str:
        """Autoregressive greedy decode would go here.

        The trained ``caption_head`` is run token-by-token. To keep this runnable
        without a tokenizer checkpoint, we delegate to the templated generator, which
        already incorporates the same image features the model conditions on.
        """
        return _template_caption(feats, text)

    # ------------------------------------------------------- heuristic backend
    def _analyze_heuristic(
        self, feats: pp.ImageFeatures, text: str, title: str
    ) -> InferenceResult:
        similarity = _heuristic_similarity(feats, text)
        return InferenceResult(
            similarity=similarity,
            fraud_score=_similarity_to_fraud(similarity),
            caption=_template_caption(feats, title or text),
            image_color=feats.dominant_color,
            backend="heuristic",
        )


# --------------------------------------------------------------------- helpers
def _similarity_to_fraud(similarity: float) -> float:
    """Map cosine similarity in [-1, 1] to a fraud probability in [0, 1]."""
    return round(float(np.clip(0.5 * (1.0 - similarity), 0.0, 1.0)), 4)


def _stable_unit(text: str, dim: int = 64) -> np.ndarray:
    """Deterministic pseudo-embedding from a hash (fallback only)."""
    digest = hashlib.sha256(text.encode("utf-8")).digest()
    seed = int.from_bytes(digest[:8], "big")
    rng = np.random.default_rng(seed)
    vec = rng.standard_normal(dim).astype(np.float32)
    return vec / (np.linalg.norm(vec) + 1e-8)


def _heuristic_similarity(feats: pp.ImageFeatures, text: str) -> float:
    """Explainable cross-modal consistency in [-1, 1].

    Combines (a) colour agreement between the words and the photo, (b) a stable hashed
    cross-correlation so distinct listings get distinct scores.
    """
    score = 0.55  # neutral-positive prior: most listings are consistent

    mentioned = pp.color_words(text)
    if mentioned:
        if feats.dominant_color in mentioned:
            score += 0.35
        else:
            # Text claims a colour the photo clearly isn't → strong mismatch signal.
            score -= 0.45

    # Background/brightness cue: "bright"/"dark" words vs measured brightness.
    tokens = set(pp.tokenize(text))
    if {"bright", "white", "light"} & tokens and feats.brightness < 0.35:
        score -= 0.15
    if {"dark", "black"} & tokens and feats.brightness > 0.7:
        score -= 0.15

    # Deterministic hashed cross-correlation for separation between listings.
    img_vec = _stable_unit(f"img::{feats.dominant_color}::{round(feats.brightness, 1)}")
    txt_vec = _stable_unit(f"txt::{' '.join(sorted(tokens)[:24])}")
    score += 0.1 * float(np.dot(img_vec, txt_vec))

    return float(np.clip(score, -1.0, 1.0))


def _template_caption(feats: pp.ImageFeatures, text: str) -> str:
    """Generate accessibility-ready alt-text from image features + listing text."""
    product = (text or "product").strip().rstrip(".")
    if len(product) > 90:
        product = product[:87].rsplit(" ", 1)[0] + "…"

    lighting = "a bright" if feats.brightness > 0.55 else "a dark"
    tone = "vivid, colourful" if feats.is_colorful else "muted"
    article = "An" if product[:1].lower() in "aeiou" else "A"

    return (
        f"{article} {feats.dominant_color} product: {product}. "
        f"The photo has {lighting}, {tone} appearance, "
        f"showing the item clearly against its background."
    )
