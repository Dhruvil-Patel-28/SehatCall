"""Pluggable STT Router: Sarvam Saaras -> Groq Whisper Turbo -> Local faster-whisper."""

from __future__ import annotations

import io
import time
from dataclasses import dataclass

import httpx

from config import settings


@dataclass
class SttResult:
    transcript: str
    provider: str
    language_hint: str | None = None
    confidence: float | None = None  # None = unknown (Audit A7)
    latency_ms: float = 0.0
    fallback_used: bool = False
    errors: list[str] | None = None


class STTRouter:
    def __init__(self):
        self._local_model = None

    async def transcribe(self, audio_bytes: bytes, filename: str = "speech.wav", language: str = "hi") -> SttResult:
        errors: list[str] = []
        started = time.perf_counter()

        # 1. Sarvam Saaras (when API key is set)
        if settings.sarvam_api_key:
            try:
                text, lang = await self._sarvam_stt(audio_bytes, filename, language)
                return SttResult(
                    transcript=text,
                    provider="sarvam-saaras",
                    language_hint=lang,
                    confidence=None,
                    latency_ms=round((time.perf_counter() - started) * 1000, 1),
                    fallback_used=False,
                    errors=errors,
                )
            except Exception as exc:
                errors.append(f"sarvam:{type(exc).__name__}:{exc}")

        # 2. Groq whisper-large-v3-turbo (free tier)
        if settings.groq_api_key:
            try:
                text, lang = await self._groq_stt(audio_bytes, filename)
                return SttResult(
                    transcript=text,
                    provider="groq-whisper-turbo",
                    language_hint=lang,
                    confidence=None,
                    latency_ms=round((time.perf_counter() - started) * 1000, 1),
                    fallback_used=bool(errors),
                    errors=errors,
                )
            except Exception as exc:
                errors.append(f"groq-stt:{type(exc).__name__}:{exc}")

        # 3. Local faster-whisper (optional GPU/CPU fallback)
        if settings.local_whisper_enabled:
            try:
                text, lang = self._local_whisper_stt(audio_bytes)
                return SttResult(
                    transcript=text,
                    provider=f"faster-whisper-{settings.local_whisper_model}",
                    language_hint=lang,
                    confidence=None,
                    latency_ms=round((time.perf_counter() - started) * 1000, 1),
                    fallback_used=True,
                    errors=errors,
                )
            except Exception as exc:
                errors.append(f"local-whisper:{type(exc).__name__}:{exc}")

        return SttResult(
            transcript="",
            provider="none",
            language_hint=None,
            confidence=None,
            latency_ms=round((time.perf_counter() - started) * 1000, 1),
            fallback_used=True,
            errors=errors or ["no_stt_provider_configured"],
        )

    async def _sarvam_stt(self, audio_bytes: bytes, filename: str, language: str) -> tuple[str, str | None]:
        lang_code = "mr-IN" if language.startswith("mr") else "hi-IN"
        async with httpx.AsyncClient(timeout=12.0) as client:
            resp = await client.post(
                "https://api.sarvam.ai/speech-to-text",
                headers={"api-subscription-key": settings.sarvam_api_key},
                data={"model": settings.sarvam_stt_model, "language_code": lang_code},
                files={"file": (filename, audio_bytes, "audio/wav")},
            )
            resp.raise_for_status()
            body = resp.json()
            return body.get("transcript", "").strip(), body.get("language_code")

    async def _groq_stt(self, audio_bytes: bytes, filename: str) -> tuple[str, str | None]:
        async with httpx.AsyncClient(timeout=12.0) as client:
            resp = await client.post(
                "https://api.groq.com/openai/v1/audio/transcriptions",
                headers={"Authorization": f"Bearer {settings.groq_api_key}"},
                data={
                    "model": settings.groq_stt_model,
                    "response_format": "verbose_json",
                    "prompt": "Hindi Marathi Hinglish healthcare OPD medicines Savita Ramesh Meenakshi",
                },
                files={"file": (filename, audio_bytes, "audio/wav")},
            )
            resp.raise_for_status()
            body = resp.json()
            return body.get("text", "").strip(), body.get("language")

    def _local_whisper_stt(self, audio_bytes: bytes) -> tuple[str, str | None]:
        from faster_whisper import WhisperModel  # type: ignore

        if self._local_model is None:
            self._local_model = WhisperModel(settings.local_whisper_model, device="auto", compute_type="int8")
        segments, info = self._local_model.transcribe(io.BytesIO(audio_bytes), beam_size=1)
        text = " ".join(seg.text.strip() for seg in segments).strip()
        return text, getattr(info, "language", None)
