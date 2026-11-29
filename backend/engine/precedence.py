"""Deterministic 4-level input precedence gate evaluated before every FSM/LLM step."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from .normalizer import NormalizedTurn, normalize_utterance


@dataclass
class PrecedenceOutcome:
    action: str  # "ui_control" | "tier0_emergency" | "speech_control" | "unclear_retry" | "asr_handoff" | "proceed"
    normalized: NormalizedTurn
    control_kind: str | None = None
    reason: str = ""


_GARBLED_TOKENS = {"", "...", "[noise]", "[inaudible]", "[silence]", "noise", "garbled", "hmm", "uh"}


def evaluate_precedence(
    *,
    raw_text: str,
    ui_event: str | None = None,
    silence_seconds: float = 0.0,
    stt_confidence: float | None = None,
    consecutive_unclear: int = 0,
    max_unclear: int = 2,
    silence_limit: float = 8.0,
) -> PrecedenceOutcome:
    """
    Strictly enforces SehatCall v2.0 precedence:
      1. Explicit UI Control (stop_playback / hangup / repeat_last / slow_mode)
      2. Tier-0 Emergency Hard Intercept (fires pre-auth & pre-confidence!)
      3. Speech Control Keywords ("dheere boliye" / "repeat")
      4. Missing/Low-Confidence / Empty / 8s Silence Gate
      5. Valid utterance -> proceed to FSM & LLM
    """
    norm = normalize_utterance(raw_text)

    # Priority 1: Explicit UI Control
    if ui_event in ("stop_playback", "hangup", "repeat_last", "toggle_slow_mode", "set_speed_075", "set_speed_090"):
        return PrecedenceOutcome(
            action="ui_control",
            normalized=norm,
            control_kind=ui_event,
            reason=f"Explicit UI control: {ui_event}",
        )

    # Priority 2: Tier-0 Emergency Bypass (evaluated BEFORE confidence, silence, or auth!)
    if norm.tier0_tags:
        return PrecedenceOutcome(
            action="tier0_emergency",
            normalized=norm,
            reason=f"Tier-0 clinical keywords matched: {', '.join(norm.tier0_tags)}",
        )

    # Priority 3: Spoken Slow / Repeat Request
    if "UX_SLOW_DOWN" in norm.tags:
        return PrecedenceOutcome(
            action="speech_control",
            normalized=norm,
            control_kind="slow_and_repeat",
            reason="Caller requested slower speech rate (0.75x)",
        )
    if "UX_REPEAT" in norm.tags and len(norm.latin_text.split()) <= 6:
        return PrecedenceOutcome(
            action="speech_control",
            normalized=norm,
            control_kind="repeat_only",
            reason="Caller requested repeat of last instruction",
        )

    # Priority 4: Silence or Unclear / Missing-Confidence Gate
    cleaned = norm.latin_text.strip(" .,!?-")
    is_low_conf = stt_confidence is not None and stt_confidence < 0.70
    is_garbled = (
        silence_seconds >= silence_limit
        or cleaned in _GARBLED_TOKENS
        or len(cleaned) < 2
        or "[noise]" in raw_text.lower()
        or "[garbled]" in raw_text.lower()
        or is_low_conf
    )

    if is_garbled:
        if silence_seconds >= silence_limit or (consecutive_unclear + 1) >= max_unclear:
            return PrecedenceOutcome(
                action="asr_handoff",
                normalized=norm,
                reason="Repeated unclear speech or >=8s silence; handing off to nurse",
            )
        return PrecedenceOutcome(
            action="unclear_retry",
            normalized=norm,
            reason="Unclear audio or borderline speech; asking simple binary confirmation",
        )

    return PrecedenceOutcome(action="proceed", normalized=norm, reason="Valid utterance")
