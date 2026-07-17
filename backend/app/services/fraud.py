"""Turn a raw similarity score into a fraud verdict + explanation."""

from __future__ import annotations

from app.schemas import Verdict

# Listings within this band above the threshold are "suspicious" rather than clean.
_SUSPICIOUS_MARGIN = 0.15


def decide(similarity: float, threshold: float, image_color: str) -> tuple[Verdict, str]:
    """Map an image/text similarity to a verdict and a human-readable reason."""
    if similarity < threshold:
        return (
            Verdict.FRAUDULENT,
            (
                f"The product image (dominant colour: {image_color}) does not match the "
                f"listing text. Cross-modal similarity {similarity:.2f} is below the "
                f"fraud threshold {threshold:.2f}."
            ),
        )
    if similarity < threshold + _SUSPICIOUS_MARGIN:
        return (
            Verdict.SUSPICIOUS,
            (
                f"Image and text are only weakly consistent (similarity {similarity:.2f}). "
                "Manual review is recommended."
            ),
        )
    return (
        Verdict.LEGITIMATE,
        (
            f"Image and text are consistent (similarity {similarity:.2f}); the listing "
            "appears genuine."
        ),
    )
