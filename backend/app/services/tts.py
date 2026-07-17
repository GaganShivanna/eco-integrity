"""Local, offline Text-to-Speech with asynchronous, chunked audio streaming.

The engine is backend-agnostic and picks the best *open-source / offline* synthesiser
available on the host, in priority order:

1. ``espeak-ng`` / ``espeak``  – open-source, cross-platform, emits WAV directly.
2. ``pyttsx3``                 – open-source Python wrapper (when it yields a real WAV).
3. macOS ``say``               – offline system synth (high quality) as a portable mac path.
4. a synthesised tone          – guarantees the endpoint always returns valid audio.

All backends are normalised to **16-bit mono PCM WAV** (Python 3.13+ removed ``aifc``, so
non-WAV formats are never relied upon). The :meth:`TTSEngine.stream` coroutine performs
*sentence-level progressive synthesis*: it emits a streaming WAV header immediately, then
yields each sentence's PCM frames as soon as it is rendered — giving the React client
low-latency, real-time playback.
"""

from __future__ import annotations

import asyncio
import io
import logging
import re
import shutil
import struct
import subprocess
import tempfile
import wave
from pathlib import Path

from app.config import Settings

logger = logging.getLogger(__name__)

_SENTENCE_RE = re.compile(r"(?<=[.!?])\s+")
_STREAM_SIZE = 0xFFFFFFFF  # "unknown length" marker for streamed WAV headers
_SYNTH_TIMEOUT = 30  # seconds before a synth subprocess is abandoned for the tone fallback


class TTSEngine:
    def __init__(self, settings: Settings):
        self.settings = settings
        self.sample_rate = settings.tts_sample_rate
        self.backend = self._detect_backend()
        logger.info("TTS backend: %s", self.backend)

    # ------------------------------------------------------------- detection
    def _detect_backend(self) -> str:
        forced = self.settings.tts_backend
        if forced:
            return forced
        # espeak(-ng) and macOS `say` both emit real WAV PCM, so they are preferred.
        # pyttsx3 is kept as a portable last resort because on macOS it produces AIFF
        # (which Python 3.13+ can no longer parse without `aifc`).
        if shutil.which("espeak-ng") or shutil.which("espeak"):
            return "espeak"
        if shutil.which("say"):
            return "say"
        if _pyttsx3_available():
            return "pyttsx3"
        return "tone"

    # --------------------------------------------------------------- public
    async def stream(self, text: str):
        """Yield a single, valid WAV stream as async PCM chunks (low latency)."""
        sentences = _split_sentences(text)
        loop = asyncio.get_running_loop()

        header_sent = False
        for sentence in sentences:
            wav_bytes = await loop.run_in_executor(None, self._synth_wav, sentence)
            params, frames = _read_pcm(wav_bytes)
            if not header_sent:
                yield _stream_header(params)
                header_sent = True
            # Re-chunk the sentence's PCM into network-sized frames.
            for i in range(0, len(frames), self.settings.tts_chunk_size):
                yield frames[i : i + self.settings.tts_chunk_size]
                await asyncio.sleep(0)  # cooperate with the event loop

        if not header_sent:  # empty text → emit a tiny valid silent clip
            params, frames = _read_pcm(_tone_wav("", self.sample_rate))
            yield _stream_header(params)
            yield frames

    def synthesize(self, text: str) -> bytes:
        """Synchronous: return a complete, exact-length WAV (used by tests/tools)."""
        return self._synth_wav(text)

    # --------------------------------------------------------- backends
    def _synth_wav(self, text: str) -> bytes:
        text = text.strip() or " "
        try:
            if self.backend == "espeak":
                wav = self._synth_espeak(text)
            elif self.backend == "pyttsx3":
                wav = self._synth_pyttsx3(text)
            elif self.backend == "say":
                wav = self._synth_say(text)
            else:
                wav = _tone_wav(text, self.sample_rate)
            # Guard against engines that exit 0 but emit no audio (e.g. a sandboxed
            # speech service): degrade to an audible tone rather than silence.
            if _frame_count(wav) == 0:
                raise ValueError("engine produced empty audio")
            return wav
        except Exception as exc:  # pragma: no cover - defensive
            logger.warning("TTS backend '%s' failed (%s); using tone.", self.backend, exc)
        return _tone_wav(text, self.sample_rate)

    def _synth_espeak(self, text: str) -> bytes:
        binary = shutil.which("espeak-ng") or shutil.which("espeak")
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "out.wav"
            subprocess.run(
                [binary, "-w", str(out), "-s", str(self.settings.tts_rate), text],
                check=True,
                capture_output=True,
                timeout=_SYNTH_TIMEOUT,
            )
            return out.read_bytes()

    def _synth_say(self, text: str) -> bytes:
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "out.wav"
            cmd = [
                "say",
                "-o",
                str(out),
                "--file-format=WAVE",
                f"--data-format=LEI16@{self.sample_rate}",
                "-r",
                str(self.settings.tts_rate),
            ]
            if self.settings.tts_voice:
                cmd += ["-v", self.settings.tts_voice]
            cmd.append(text)
            subprocess.run(cmd, check=True, capture_output=True, timeout=_SYNTH_TIMEOUT)
            return out.read_bytes()

    def _synth_pyttsx3(self, text: str) -> bytes:
        import pyttsx3  # noqa: WPS433

        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "out.wav"
            engine = pyttsx3.init()
            engine.setProperty("rate", self.settings.tts_rate)
            if self.settings.tts_voice:
                engine.setProperty("voice", self.settings.tts_voice)
            engine.save_to_file(text, str(out))
            engine.runAndWait()
            data = out.read_bytes()
            if data[:4] != b"RIFF":  # e.g. macOS pyttsx3 writes AIFF → unusable here
                raise ValueError("pyttsx3 did not produce a WAV file")
            return data


# ----------------------------------------------------------------- helpers
def _pyttsx3_available() -> bool:
    try:
        import pyttsx3  # noqa: F401,WPS433
        return True
    except Exception:
        return False


def _split_sentences(text: str) -> list[str]:
    text = (text or "").strip()
    if not text:
        return []
    return [s for s in _SENTENCE_RE.split(text) if s.strip()]


def _frame_count(wav_bytes: bytes) -> int:
    try:
        with wave.open(io.BytesIO(wav_bytes), "rb") as wf:
            return wf.getnframes()
    except Exception:
        return 0


def _read_pcm(wav_bytes: bytes) -> tuple[tuple[int, int, int], bytes]:
    """Return ((nchannels, sampwidth, framerate), raw_frames) from a WAV blob."""
    with wave.open(io.BytesIO(wav_bytes), "rb") as wf:
        params = (wf.getnchannels(), wf.getsampwidth(), wf.getframerate())
        frames = wf.readframes(wf.getnframes())
    return params, frames


def _stream_header(params: tuple[int, int, int]) -> bytes:
    """A 44-byte PCM WAV header with 'unknown' sizes for chunked streaming."""
    nchannels, sampwidth, framerate = params
    byte_rate = framerate * nchannels * sampwidth
    block_align = nchannels * sampwidth
    return b"".join(
        [
            b"RIFF",
            struct.pack("<I", _STREAM_SIZE),
            b"WAVE",
            b"fmt ",
            struct.pack("<IHHIIHH", 16, 1, nchannels, framerate, byte_rate, block_align, sampwidth * 8),
            b"data",
            struct.pack("<I", _STREAM_SIZE),
        ]
    )


def _tone_wav(text: str, sample_rate: int) -> bytes:
    """Deterministic fallback: a short, gentle tone whose length scales with text.

    Not speech, but guarantees the streaming contract holds even with no TTS engine.
    """
    import math

    words = max(1, len((text or "").split()))
    duration = min(8.0, 0.35 * words)
    n = int(sample_rate * duration)
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        frames = bytearray()
        for i in range(n):
            # Soft 220 Hz sine with a slow tremolo so it is clearly "placeholder audio".
            env = 0.3 * (1.0 + math.sin(2 * math.pi * 3 * i / sample_rate)) / 2.0
            sample = int(12000 * env * math.sin(2 * math.pi * 220 * i / sample_rate))
            frames += struct.pack("<h", sample)
        wf.writeframes(bytes(frames))
    return buf.getvalue()
