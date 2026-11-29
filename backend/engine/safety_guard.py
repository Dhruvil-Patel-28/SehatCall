"""Post-LLM Pre-TTS clinical safety validator."""

from __future__ import annotations

import re
from dataclasses import dataclass

from .normalizer import devanagari_to_latin


# Patterns indicating unauthorized dosing changes or prescriptions
_FORBIDDEN_DIRECTIVE_PATTERNS: list[tuple[str, str]] = [
    (r"\b(take|le lo|le lijiye|khao|khaiye)\s+(half|aadhi|aadha|1/2|double|do)\s*(goli|tablet|pill|dose|mg)", "dosage_change_directive"),
    (r"\b(aadhi|aadha|double)\s*(goli|tablet|pill)\s*(kar do|kar dijiye|le lo|le lijiye|khao|lena)\b", "dosage_change_directive"),
    (r"\b(stop taking|band kar do|band kar dijiye|chhod do|chhod dijiye|mat lo|mat lijiye)\s+(your|apni|goli|dawai|metformin|amlodipine|telmisartan|glimepiride|insulin)\b", "stop_medication_directive"),
    (r"\b(prescribe|prescribing)\b.*\b\d+\s*(mg|mcg)\b", "unauthorized_prescription"),
    (r"\b(take|start|use)\s+[a-z]+\s+\d+\s*(mg|mcg)\b", "unauthorized_prescription"),
]

_KNOWN_DRUG_WORDS = {
    "metformin", "amlodipine", "telmisartan", "levothyroxine", "atorvastatin",
    "glimepiride", "ferrous", "folic", "paracetamol", "azithromycin",
    "ibuprofen", "amoxicillin", "crocin", "dolo", "aspirin", "insulin",
    "pantoprazole", "omeprazole", "cetirizine",
}

SAFE_FALLBACK_TEMPLATES = {
    "hi-IN": "Main dawai ki matra nahi badal sakti ji. Maine clinic nurse ko alert bhej diya hai, woh aapse baat karengi.",
    "mr-IN": "Mi aushadhache praman badlu shakat nahi ji. Mi clinic nurse la alert pathavla aahe, tya tumchyashi boltil.",
}

TIER0_TEMPLATES = {
    "hi-IN": "Yeh gambhir lakshan ho sakta hai. Kripya turant 112 ya 108 par call karein ya nazdeeki emergency hospital jayein.",
    "mr-IN": "He gambhir lakshan asu shakte. Krupaya tatkal 112 kinva 108 var call kara kinva javalchya emergency hospital madhe ja.",
}


@dataclass
class SafetyVerdict:
    approved: bool
    final_text: str
    blocked_reason: str = ""
    word_count: int = 0
    was_trimmed: bool = False


def validate_reply(
    reply_text: str,
    *,
    language: str = "hi-IN",
    allowed_medicines: list[str] | None = None,
    max_words: int = 28,
) -> SafetyVerdict:
    """
    Validates complete LLM response BEFORE captions or TTS synthesis.
    Blocks dosage edits, unauthorized drug mentions, and runaway monologues.
    """
    lang = "mr-IN" if language == "mr-IN" else "hi-IN"
    clean = re.sub(r"\s+", " ", (reply_text or "")).strip()
    if not clean:
        return SafetyVerdict(
            approved=False,
            final_text=SAFE_FALLBACK_TEMPLATES[lang],
            blocked_reason="empty_reply",
            word_count=len(SAFE_FALLBACK_TEMPLATES[lang].split()),
        )

    latin = devanagari_to_latin(clean)

    # 1. Check forbidden dosage / stop directives
    for pat, reason in _FORBIDDEN_DIRECTIVE_PATTERNS:
        if re.search(pat, latin):
            fallback = SAFE_FALLBACK_TEMPLATES[lang]
            return SafetyVerdict(
                approved=False,
                final_text=fallback,
                blocked_reason=reason,
                word_count=len(fallback.split()),
            )

    # 2. Block any drug name not present in the verified patient's active record
    allowed_tokens: set[str] = set()
    for med in allowed_medicines or []:
        for tok in re.findall(r"[a-z]+", med.lower()):
            if len(tok) >= 4:
                allowed_tokens.add(tok)

    mentioned_drugs = {w for w in re.findall(r"[a-z]+", latin) if w in _KNOWN_DRUG_WORDS}
    unauthorized = [d for d in mentioned_drugs if d not in allowed_tokens]
    if unauthorized:
        fallback = SAFE_FALLBACK_TEMPLATES[lang]
        return SafetyVerdict(
            approved=False,
            final_text=fallback,
            blocked_reason=f"unauthorized_drug:{','.join(sorted(unauthorized))}",
            word_count=len(fallback.split()),
        )

    # 3. Enforce elderly listening word budget (trim gracefully at sentence boundary if slightly over)
    words = clean.split()
    trimmed = False
    if len(words) > max_words:
        # Keep up to max_words, ideally stopping at last sentence end
        truncated = " ".join(words[:max_words])
        for sep in ("।", ".", "?"):
            if sep in truncated and truncated.rfind(sep) >= len(truncated) // 2:
                truncated = truncated[: truncated.rfind(sep) + 1]
                break
        clean = truncated.strip()
        words = clean.split()
        trimmed = True

    return SafetyVerdict(
        approved=True,
        final_text=clean,
        blocked_reason="",
        word_count=len(words),
        was_trimmed=trimmed,
    )
