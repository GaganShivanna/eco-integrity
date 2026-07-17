"""Post-process generated captions into speech-friendly accessibility text."""

from __future__ import annotations

import re

_ABBREVIATIONS = {
    r"\bw/\b": "with",
    r"\b&\b": "and",
    r"\bpcs\b": "pieces",
    r"\bqty\b": "quantity",
    r"\bin\.\b": "inch",
    r"\bcm\b": "centimetres",
}


def to_speech_text(caption: str) -> str:
    """Make a caption sound natural when read aloud by the TTS engine."""
    text = caption.strip()
    for pattern, repl in _ABBREVIATIONS.items():
        text = re.sub(pattern, repl, text, flags=re.IGNORECASE)
    text = re.sub(r"\s+", " ", text)
    if text and text[-1] not in ".!?":
        text += "."
    return text
