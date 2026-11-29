"""Pluggable TTS Router: Sarvam Bulbul -> Keyless Edge-TTS -> Caption Fallback."""

from __future__ import annotations

import base64
import time
from dataclasses import dataclass

import edge_tts
import httpx

from config import settings


EDGE_VOICES = {
    "hi-IN": "hi-IN-SwaraNeural",
    "mr-IN": "mr-IN-AarohiNeural",
}


@dataclass
class TtsResult:
    audio_b64: str | None
    audio_mime: str
    provider: str
    latency_ms: float
    fallback_used: bool
    errors: list[str]


class TTSRouter:
    async def synthesize(self, text: str, *, language: str = "hi-IN", playback_speed: float = 0.9) -> TtsResult:
        errors: list[str] = []
        started = time.perf_counter()
        lang = "mr-IN" if language == "mr-IN" else "hi-IN"

        # 1. Sarvam Bulbul (when SARVAM_API_KEY configured)
        if settings.sarvam_api_key:
            try:
                b64 = await self._sarvam_tts(text, lang, playback_speed)
                return TtsResult(
                    audio_b64=b64,
                    audio_mime="audio/wav",
                    provider="sarvam-bulbul",
                    latency_ms=round((time.perf_counter() - started) * 1000, 1),
                    fallback_used=False,
                    errors=errors,
                )
            except Exception as exc:
                errors.append(f"sarvam-tts:{type(exc).__name__}:{exc}")

        # 2. Keyless Microsoft Edge Neural TTS (zero API key, native rate control)
        try:
            mp3_bytes = await self._edge_tts(text, lang, playback_speed)
            return TtsResult(
                audio_b64=base64.b64encode(mp3_bytes).decode("ascii"),
                audio_mime="audio/mpeg",
                provider="edge-tts",
                latency_ms=round((time.perf_counter() - started) * 1000, 1),
                fallback_used=bool(errors),
                errors=errors,
            )
        except Exception as exc:
            errors.append(f"edge-tts:{type(exc).__name__}:{exc}")

        # 3. Offline Caption / Browser SpeechSynthesis fallback
        return TtsResult(
            audio_b64=None,
            audio_mime="",
            provider="captions-only",
            latency_ms=round((time.perf_counter() - started) * 1000, 1),
            fallback_used=True,
            errors=errors,
        )

    async def _sarvam_tts(self, text: str, lang: str, speed: float) -> str:
        speaker = "anushka" if lang == "hi-IN" else "manisha"
        async with httpx.AsyncClient(timeout=12.0) as client:
            resp = await client.post(
                "https://api.sarvam.ai/text-to-speech",
                headers={
                    "api-subscription-key": settings.sarvam_api_key,
                    "Content-Type": "application/json",
                },
                json={
                    "text": text,
                    "target_language_code": lang,
                    "speaker": speaker,
                    "pace": 0.75 if speed <= 0.8 else 0.9,
                    "model": settings.sarvam_tts_model,
                    "enable_preprocessing": True,
                },
            )
            resp.raise_for_status()
            audios = resp.json().get("audios") or []
            if not audios:
                raise ValueError("Sarvam returned empty audio list")
            return audios[0]

    async def _edge_tts(self, text: str, lang: str, speed: float) -> bytes:
        voice = EDGE_VOICES[lang]
        rate = "-25%" if speed <= 0.8 else "-10%"
        comm = edge_tts.Communicate(text=text, voice=voice, rate=rate)
        chunks = bytearray()
        async for chunk in comm.stream():
            if chunk["type"] == "audio":
                chunks.extend(chunk["data"])
        if not chunks:
            raise ValueError("edge-tts generated 0 audio bytes")
        return bytes(chunks)
