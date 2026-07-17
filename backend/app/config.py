"""Application configuration.

All settings can be overridden via environment variables (prefix ``ECO_``) or a
``.env`` file placed in the ``backend`` directory.
"""

from __future__ import annotations

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="ECO_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # --- App ---
    app_name: str = "Eco-Integrity"
    debug: bool = False
    cors_origins: list[str] = ["http://localhost:5173", "http://127.0.0.1:5173"]

    # --- Model ---
    # Path to a trained dual-tower checkpoint (.keras). When missing or TF is not
    # installed, the inference service falls back to the heuristic engine.
    model_path: str = "artifacts/dual_tower.keras"
    text_encoder_preset: str = "deberta_v3_base_en"
    image_size: int = 224
    embedding_dim: int = 256
    # Cosine-similarity threshold below which a listing is flagged as fraudulent.
    fraud_threshold: float = 0.35

    # --- TTS ---
    # Force a specific engine ("espeak" | "say" | "pyttsx3" | "tone"); None = auto-detect.
    tts_backend: str | None = None
    tts_voice: str | None = None          # platform voice id; None = system default
    tts_rate: int = 175                    # words per minute
    tts_chunk_size: int = 4096             # bytes per streamed audio chunk
    tts_sample_rate: int = 22050


@lru_cache
def get_settings() -> Settings:
    return Settings()
