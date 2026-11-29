"""Scoped backend tools with verification lock & typed contracts."""

from __future__ import annotations

import difflib
import re
from datetime import datetime, timedelta
from typing import Any
from zoneinfo import ZoneInfo

from data.db import Database
from engine.normalizer import devanagari_to_latin

IST = ZoneInfo("Asia/Kolkata")

PRE_AUTH_TOOLS = {"verify_patient", "schedule_callback", "flag_nurse_callback", "set_speech_mode"}
POST_AUTH_TOOLS = PRE_AUTH_TOOLS | {"log_call_update", "preview_family_sms"}

TOOL_DECLARATIONS: list[dict[str, Any]] = [
    {
        "name": "verify_patient",
        "description": "Verify caller identity using spoken name and approximate age before disclosing any health data.",
        "parameters": {
            "type": "object",
            "properties": {
                "name": {"type": "string", "description": "Spoken caller name"},
                "age": {"type": "integer", "description": "Spoken caller age if provided"},
                "confirmation_ack": {"type": "boolean", "description": "True if caller explicitly confirmed suggested identity"},
            },
            "required": ["name"],
        },
    },
    {
        "name": "schedule_callback",
        "description": "Schedule a dated Asia/Kolkata callback window when a relative answers or caller asks to call later.",
        "parameters": {
            "type": "object",
            "properties": {
                "callback_datetime_ist": {"type": "string", "description": "ISO-8601 timestamp with +05:30 or HH:MM time"},
                "caller_relation": {"type": "string", "description": "e.g., son, daughter, relative, self"},
                "note": {"type": "string", "description": "Brief scheduling note without medical data"},
            },
            "required": ["callback_datetime_ist", "caller_relation"],
        },
    },
    {
        "name": "flag_nurse_callback",
        "description": "Queue a clinical escalation ticket on the Nurse Desk. Works both before and after verification.",
        "parameters": {
            "type": "object",
            "properties": {
                "reason": {
                    "type": "string",
                    "enum": ["emergency_advised", "side_effect", "fasting_doubt", "dropout_3plus", "dosage_change_request", "asr_handoff", "refill_stockout"],
                },
                "severity": {
                    "type": "string",
                    "enum": ["tier_0_emergency", "tier_1_nurse_24h", "tier_2_next_opd"],
                },
                "clinical_tags": {"type": "array", "items": {"type": "string"}},
                "summary": {"type": "string"},
            },
            "required": ["reason", "severity", "summary"],
        },
    },
    {
        "name": "set_speech_mode",
        "description": "Update call language (hi-IN or mr-IN) and TTS playback speed (0.9 or 0.75).",
        "parameters": {
            "type": "object",
            "properties": {
                "language": {"type": "string", "enum": ["hi-IN", "mr-IN"]},
                "playback_speed": {"type": "number", "enum": [0.9, 0.75]},
            },
            "required": ["language", "playback_speed"],
        },
    },
    {
        "name": "log_call_update",
        "description": "Record verified patient call outcome, adherence status, and 4-state teach-back result.",
        "parameters": {
            "type": "object",
            "properties": {
                "call_status": {"type": "string", "enum": ["completed", "rescheduled", "incomplete_handoff", "aborted"]},
                "adherence_status": {"type": "string", "enum": ["on_track", "missed_1_2_days", "silent_dropout_3plus", "unknown"]},
                "missed_days": {"type": "integer"},
                "teach_back_status": {"type": "string", "enum": ["not_attempted", "first_try", "corrected", "failed"]},
                "summary_note": {"type": "string"},
            },
            "required": ["call_status", "adherence_status", "teach_back_status"],
        },
    },
    {
        "name": "preview_family_sms",
        "description": "Generate a concise 1-line family SMS preview only after verified patient explicitly consents.",
        "parameters": {
            "type": "object",
            "properties": {
                "consent_confirmed": {"type": "boolean"},
            },
            "required": ["consent_confirmed"],
        },
    },
]


def get_scoped_tool_schemas(is_verified: bool) -> list[dict[str, Any]]:
    allowed = POST_AUTH_TOOLS if is_verified else PRE_AUTH_TOOLS
    return [t for t in TOOL_DECLARATIONS if t["name"] in allowed]


def _normalize_ist_datetime(raw: str, ref_iso: str) -> str:
    raw = (raw or "").strip()
    if re.match(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}", raw):
        if "+" not in raw and not raw.endswith("Z"):
            return f"{raw}:00+05:30" if len(raw) == 16 else f"{raw}+05:30"
        return raw
    ref_dt = datetime.fromisoformat(ref_iso).astimezone(IST)
    m = re.search(r"(\d{1,2})(?::(\d{2}))?", raw)
    hour = int(m.group(1)) if m else 19
    minute = int(m.group(2)) if m and m.group(2) else 0
    if hour < 12 and any(k in raw.lower() for k in ("pm", "shaam", "evening", "raat", "ratri")):
        hour += 12
    target = ref_dt.replace(hour=hour % 24, minute=minute, second=0, microsecond=0)
    if target <= ref_dt:
        target = target + timedelta(days=1)
    return target.isoformat(timespec="seconds")


class ToolExecutor:
    """Executes verified backend tools against SQLite and updates in-call state."""

    def __init__(self, db: Database, call_id: str, line_id: str, state: dict[str, Any], ref_now_ist: str):
        self.db = db
        self.call_id = call_id
        self.line_id = line_id
        self.state = state
        self.ref_now_ist = ref_now_ist

    def execute(self, name: str, args: dict[str, Any]) -> dict[str, Any]:
        is_verified = bool(self.state.get("verified_patient_id"))
        allowed = POST_AUTH_TOOLS if is_verified else PRE_AUTH_TOOLS
        if name not in allowed:
            return {"ok": False, "error": "verification_required", "message": f"Tool {name} blocked before caller verification."}

        if name == "verify_patient":
            return self._verify_patient(**args)
        if name == "schedule_callback":
            return self._schedule_callback(**args)
        if name == "flag_nurse_callback":
            return self._flag_nurse_callback(**args)
        if name == "set_speech_mode":
            return self._set_speech_mode(**args)
        if name == "log_call_update":
            return self._log_call_update(**args)
        if name == "preview_family_sms":
            return self._preview_family_sms(**args)
        return {"ok": False, "error": f"unknown_tool:{name}"}

    def _verify_patient(self, name: str = "", age: int | None = None, confirmation_ack: bool = False) -> dict[str, Any]:
        # Handle pending confirmation shortcut
        pending_id = self.state.get("pending_candidate_id")
        if confirmation_ack and pending_id:
            return self._lock_verified(pending_id)

        spoken = devanagari_to_latin(name)
        if not spoken:
            return {"status": "not_found", "patient_id": None, "confirm_prompt_hint": None}

        candidates = self.db.list_candidates_for_matching(self.line_id)
        scored: list[tuple[float, dict[str, Any], int | None]] = []
        for c in candidates:
            targets = [devanagari_to_latin(c["name"])] + [devanagari_to_latin(a) for a in c["aliases"]]
            best_sim = 0.0
            for t in targets:
                sim = difflib.SequenceMatcher(None, spoken, t).ratio()
                if spoken in t or t in spoken:
                    sim = max(sim, 0.88)
                best_sim = max(best_sim, sim)

            age_diff = abs(int(c["age"]) - int(age)) if age is not None else None
            if age_diff is not None and age_diff > 4:
                continue
            score = best_sim
            if c["same_line"]:
                score += 0.04
            if age_diff is not None and age_diff <= 2:
                score += 0.04
            if best_sim >= 0.72:
                scored.append((score, c, age_diff))

        if not scored:
            return {"status": "not_found", "patient_id": None, "confirm_prompt_hint": None}

        scored.sort(key=lambda item: item[0], reverse=True)
        top_score, top_cand, age_diff = scored[0]
        canonical = devanagari_to_latin(top_cand["name"])
        exact_canonical = spoken == canonical

        # Immediate verification only if exact match AND age matches strictly (or canonical name without age mismatch)
        if confirmation_ack or (top_score >= 0.92 and age_diff == 0) or (exact_canonical and age_diff is None):
            return self._lock_verified(top_cand["patient_id"])

        # Keep full record & candidate list hidden internally; ask binary confirm only
        self.state["pending_candidate_id"] = top_cand["patient_id"]
        return {
            "status": "needs_confirmation",
            "patient_id": None,
            "confirm_prompt_hint": f"{top_cand['name']} ji, umar {top_cand['age']}",
        }

    def _lock_verified(self, patient_id: str) -> dict[str, Any]:
        patient = self.db.get_patient_by_id(patient_id)
        if not patient:
            return {"status": "not_found", "patient_id": None, "confirm_prompt_hint": None}
        self.state["verified_patient_id"] = patient_id
        self.state["pending_candidate_id"] = None
        self.state["caller_role"] = "patient"
        self.state["language"] = patient["preferred_language"]
        self.db.update_call(
            self.call_id,
            verified_patient_id=patient_id,
            caller_role="patient",
            language=patient["preferred_language"],
            current_state="S3_INTENT_DISCOVERY",
        )
        return {
            "status": "verified",
            "patient_id": patient_id,
            "confirm_prompt_hint": None,
        }

    def _schedule_callback(
        self, callback_datetime_ist: str = "19:00", caller_relation: str = "relative", note: str = ""
    ) -> dict[str, Any]:
        ist_iso = _normalize_ist_datetime(callback_datetime_ist, self.ref_now_ist)
        req = self.db.create_callback_request(
            call_id=self.call_id,
            line_id=self.line_id,
            requested_for_ist=ist_iso,
            caller_relation=caller_relation,
            note=note,
            patient_id=self.state.get("verified_patient_id"),
            idempotency_key=f"cb:{self.call_id}:{self.state.get('active_turn_id', 'turn')}",
        )
        self.state["caller_role"] = "relative" if not self.state.get("verified_patient_id") else "patient"
        self.db.update_call(
            self.call_id,
            caller_role=self.state["caller_role"],
            call_status="rescheduled",
            summary_note=f"Callback requested by {caller_relation} for {ist_iso}",
        )
        return {"ok": True, "request_id": req["request_id"], "requested_for_ist": ist_iso, "deduplicated": req["deduplicated"]}

    def _flag_nurse_callback(
        self,
        reason: str = "side_effect",
        severity: str = "tier_1_nurse_24h",
        clinical_tags: list[str] | None = None,
        summary: str = "",
    ) -> dict[str, Any]:
        ticket = self.db.create_nurse_ticket(
            call_id=self.call_id,
            line_id=self.line_id,
            patient_id=self.state.get("verified_patient_id"),
            reason=reason,
            severity=severity,
            clinical_tags=clinical_tags or [],
            summary=summary or f"Flagged for {reason}",
        )
        return {
            "ok": True,
            "ticket_id": ticket["ticket_id"],
            "severity": ticket["severity"],
            "deduplicated": ticket["deduplicated"],
        }

    def _set_speech_mode(self, language: str = "hi-IN", playback_speed: float = 0.9) -> dict[str, Any]:
        lang = "mr-IN" if language == "mr-IN" else "hi-IN"
        speed = 0.75 if playback_speed <= 0.8 else 0.9
        self.state["language"] = lang
        self.state["playback_speed"] = speed
        self.db.update_call(self.call_id, language=lang, playback_speed=speed)
        return {"ok": True, "language": lang, "playback_speed": speed}

    def _log_call_update(
        self,
        call_status: str = "completed",
        adherence_status: str = "unknown",
        missed_days: int = 0,
        teach_back_status: str = "not_attempted",
        summary_note: str = "",
    ) -> dict[str, Any]:
        if teach_back_status not in ("not_attempted", "first_try", "corrected", "failed"):
            teach_back_status = "not_attempted"
        self.state["teach_back_status"] = teach_back_status
        self.db.update_call(
            self.call_id,
            call_status=call_status,
            adherence_status=adherence_status,
            missed_days=int(missed_days),
            teach_back_status=teach_back_status,
            summary_note=summary_note,
            ended_at=datetime.now(IST).isoformat(timespec="seconds") if call_status != "in_progress" else None,
        )
        return {
            "ok": True,
            "call_status": call_status,
            "adherence_status": adherence_status,
            "teach_back_status": teach_back_status,
        }

    def _preview_family_sms(self, consent_confirmed: bool = False) -> dict[str, Any]:
        pid = self.state.get("verified_patient_id")
        if not pid or not consent_confirmed:
            return {"ok": False, "error": "consent_or_verification_missing"}
        patient = self.db.get_patient_by_id(pid)
        if not patient:
            return {"ok": False, "error": "patient_not_found"}
        low_meds = [m for m in patient["medicines"] if m["days_left"] <= 5]
        refill_note = (
            f" {low_meds[0]['generic_name']} refill due in {low_meds[0]['days_left']} days."
            if low_meds
            else f" Next OPD: {patient['next_opd_date_display']}."
        )
        preview = f"SehatCall: {patient['name']} ji completed check-in.{refill_note}"
        msg = self.db.create_family_message(
            call_id=self.call_id,
            patient_id=pid,
            recipient_label=patient.get("shared_phone_owner", "Family"),
            preview_text=preview,
        )
        self.state["family_sms_preview"] = preview
        return {"ok": True, "msg_id": msg["msg_id"], "preview_text": preview}
