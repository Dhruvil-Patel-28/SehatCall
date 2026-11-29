# SehatCall v2.0 Architecture Specification

**Status:** Approved working-prototype architecture. Supersedes the v1.0 draft and narrow template-only proposal. See the [reconciled audit register](blueprint-audit.md), the [phased build roadmap](roadmap.md), and the [complete engineering blueprint](../../sehatcall_complete_engineering_product_blueprint.md).

## Diagrams

| View | Editable board | Preview |
| --- | --- | --- |
| System architecture | [Excalidraw](diagrams/system-architecture.excalidraw) | [PNG](diagrams/system-architecture.png) |
| Conversation states & safety precedence | [Excalidraw](diagrams/conversation-states.excalidraw) | [PNG](diagrams/conversation-states.png) |
| Shared-phone, OPD upload & safety sequence | [Excalidraw](diagrams/shared-phone-sequence.excalidraw) | [PNG](diagrams/shared-phone-sequence.png) |
| Prototype-to-pilot roadmap | [Excalidraw](diagrams/rollout-roadmap.excalidraw) | [PNG](diagrams/rollout-roadmap.png) |

---

## Core Architectural Decisions

| Decision | Choice | Rationale |
| --- | --- | --- |
| **D1 · Orchestration Pattern** | **Guarded Single-Agent Pipeline inside a Deterministic FSM** | Delivers real AI reasoning and live backend tool calling in **one LLM hop per turn**, avoiding 2x–4x latency and free-tier quota exhaustion while keeping verification, state flow, and dosage safety 100% deterministic. |
| **D2 · Pluggable Free-First Speech & AI Stack** | **Router Chain (`Sarvam` optional $\rightarrow$ `Groq` / `Gemini Flash` / `edge-tts` / local `faster-whisper`)** | Runs 100% free out of the box (`Groq whisper-large-v3-turbo` + `Gemini 2.5 Flash` + `edge-tts`), upgrades to Indian-first speech when `SARVAM_API_KEY` (₹100 free credits) is present, and falls back to local `faster-whisper` on the host GPU (4 GB RTX 3050) if offline. |
| **D3 · Smart Dual-Mode Voice UX** | **Browser Silero VAD (`@ricky0123/vad-react`) + Instant Barge-In + Push-to-Talk / Text Switch** | Captures 16 kHz speech segments client-side with elderly pause tolerance (`~1.4s`), invalidates audio immediately via `response_id` on barge-in/stop, and includes a speaker-safe / PTT toggle for noisy demo halls. |
| **D4 · Dual-Pane Product & Demo Surface** | **Mobile Phone Simulator + Clinical Command Center (AI X-Ray, Nurse Desk, OPD Uploader)** | Pairs an authentic elderly phone UX with real-time observability (FSM state, active providers, tool JSON, safety verdicts, ms latency), a live Nurse Triage Queue, and a Gemini Vision OPD Prescription/Lab Uploader with editable preview. |
| **D5 · Storage & Concurrency** | **SQLite (WAL mode) with atomic transactions & `turn_id` idempotency** | Persists synthetic patients, medicines, labs, calls, idempotent turns, `Asia/Kolkata` callback requests, deduplicated nurse tickets, and family SMS previews with zero external DB setup. |

---

## End-to-End System Topology

```text
BROWSER (React + Vite + Tailwind)
  Left Pane: Phone Simulator                      Right Pane: Command Center
  - @ricky0123/vad-react (Silero WASM, 16kHz)     - Tab 1: Live AI X-Ray Inspector
  - Modes: Hands-Free VAD | PTT | Text | Replay   - Tab 2: Nurse Desk & Patient Records
  - Stop/Barge-In drops buffered response_id      - Tab 3: OPD Prescription/Lab Uploader
                 |                                               |
                 +------- WebSocket /ws/call/{call_id} ----------+
                 +------- REST /api/calls, /patients, /prescriptions
                 v
FASTAPI ORCHESTRATOR (Python 3.12 + uv)
  1. Event Gate      -> Deduplicate (call_id, turn_id); handle stop/repeat/slow/hangup
  2. STTRouter       -> Sarvam Saaras -> Groq whisper-large-v3-turbo -> faster-whisper (local GPU)
  3. Input Precedence-> (a) UI Stop (b) Tier-0 Emergency (c) Speech ctrl (d) Normalizer (e) Noise/Silence
  4. FSM Gate        -> S1..S6 state lock; hides medical JSON & tools until verified_patient_id is set
  5. LLMRouter       -> Gemini 2.5 Flash (250k TPM) -> Groq failover (~350-token prompt + strict tools)
  6. Pre-TTS Guard   -> Blocks dosage edits / unapproved Rx / >25w runaway before TTS & captions
  7. TTSRouter       -> Sarvam Bulbul (0.9x/0.75x) -> edge-tts (hi/mr Neural -10%/-25%, keyless)
                 |
                 v
SQLITE (WAL Mode)
  patients | medicines | lab_results | calls | call_turns | callback_requests | nurse_tickets | family_messages
```

---

## Component Boundaries

| Component | Responsibilities | Strict Boundary Rules |
| --- | --- | --- |
| **Phone Simulator UI** | Outbound/Inbound/Missed-call ringback, `@ricky0123/vad-react` capture, PTT/Text modes, `0.75x` slow/repeat controls, captions, Family SMS toast, offline replay triggers. | Never buffers or plays audio chunks whose `response_id` was cancelled or superseded. Displays only post-guard approved text. |
| **AI X-Ray, Nurse Desk & OPD Uploader** | Live per-turn telemetry stream, Nurse escalation workflow (`queued` $\rightarrow$ `acknowledged` $\rightarrow$ `resolved`), Patient/Call explorer, Gemini Vision OPD slip upload + editable preview card. | OPD extraction never writes directly to SQLite without user confirmation in the preview gate. |
| **FastAPI Session & Event Gate** | Manages WebSocket lifecycle, binds opaque `line_id` to `call_id`, validates monotonic `response_id`, enforces `(call_id, turn_id)` idempotency. | Rejects stale turns; surfaces storage errors explicitly instead of faking saved states. |
| **Deterministic Input Precedence & Normalizer** | Evaluates UI Stop $\rightarrow$ Tier-0 Emergency (`chest pain`, `saans phoolna`, `behosh`) $\rightarrow$ Speech rate keywords (`dheere boliye`) $\rightarrow$ Hindi/Marathi/Hinglish clinical lexicon tags $\rightarrow$ Empty/noise/silence gate. | Tier-0 emergencies bypass LLM creativity and execute even before caller verification. |
| **FSM & Scoped Tool Engine** | Owns state transitions (`S1`–`S6`), patient vs. relative routing, per-call verification lock, longitudinal memory injection (`~60` tokens post-auth), and typed backend tool execution. | Medical records and patient-linked logging tools are physically omitted from the LLM payload until `verified_patient_id` is locked. |
| **Pre-TTS Clinical Safety Validator** | Scans the complete short LLM reply (`<= 25 words`) before synthesis or caption display for dosage directives, unauthorized drug names, or prompt injection. | On violation, swaps reply for an approved localized safe template and triggers a `tier_1_nurse_24h` ticket automatically. |
| **Pluggable Provider Routers** | `STTRouter`, `LLMRouter`, and `TTSRouter` wrap provider credentials server-side, catch `429`/timeouts/missing keys, failover cleanly, and emit stage latency metrics. | Raw microphone audio is never persisted to SQLite; only structured turn telemetry and outcomes are stored. |

---

## Dual Patient & Relative Call Flows (Inbound & Outbound)

Every call—whether outbound scheduled check-in, direct inbound call, or missed-call ringback—starts generically in `S1_GREETING_LANG_LOCK` and supports **both patients and family relatives**:

| Caller & Situation | Routing & Verification | Permitted Output & Persistence |
| --- | --- | --- |
| **Relative answers or calls in** *(scheduling / unavailable elder)* | Moves to `S2A_RESCHEDULE`. Never requires patient records. | Collects `Asia/Kolkata` date/time window, calls `schedule_callback`, speaks generic confirmation, and closes with **zero profile fields leaked**. |
| **Relative hands phone to patient** | Seamless transition from `S2A` back to `S2_VERIFY`. | Verifies parent via `verify_patient(name, age)` before disclosing any lab or medicine details. |
| **Relative or Patient reports Tier-0 emergency** | Global interrupt fires **regardless of verification state**. | Hard template instructs calling `112 / 108` / nearest ER immediately; creates `tier_0_emergency` ticket (linked to `patient_id` if verified, or `call_id` if unverified). |
| **Patient answers or calls in** | Runs per-call `verify_patient(name, age)` (even on repeat calls on shared line `LINE_PATIL_SHARED`). | Unlocks compact longitudinal summary + visual pill cues + lab deltas + refill alerts + `S5_TEACH_BACK` (`first_try`, `corrected`, `failed`, `not_attempted`). |
| **Caller asks to change/skip/halve dose** *(e.g. fasting or coaxing)* | Intercepted by normalizer/LLM refusal + Pre-TTS guard. | Refuses dosage change warmly, logs `flag_nurse_callback(reason, "tier_1_nurse_24h")`, confirms nurse callback. |
| **Unclear speech / 8s silence / 2 failed turns** | Confidence treated as `unknown` if provider omits score; uses binary forced-choice clarification once, then hands off. | Closes gently with `incomplete_handoff` + `asr_handoff` nurse ticket; zero guessing on clinical values. |

---

## Backend Tool Contracts

```python
verify_patient(name: str, age: int | None = None, confirmation_ack: bool = False) -> dict
# Matches phonetic Indian transliterations internally (+/- 2 yrs). Keeps candidate lists hidden.
# Returns: {"status": "verified" | "needs_confirmation" | "not_found", "patient_id": str | None, "confirm_prompt_hint": str | None}

schedule_callback(callback_datetime_ist: str, caller_relation: str, note: str = "") -> dict
# Records Asia/Kolkata timestamped callback request on current line_id / call_id without disclosing medical facts.

flag_nurse_callback(reason: str, severity: str, clinical_tags: list[str], summary: str) -> dict
# severity: "tier_0_emergency" | "tier_1_nurse_24h" | "tier_2_next_opd"
# Works both pre-auth (call_id only) and post-auth (patient_id). Deduplicates identical reason per patient/line within 24h unless worsening.

log_call_update(
    call_status: str,         # "completed" | "rescheduled" | "incomplete_handoff" | "aborted"
    adherence_status: str,    # "on_track" | "missed_1_2_days" | "silent_dropout_3plus" | "unknown"
    missed_days: int = 0,
    teach_back_status: str = "not_attempted",  # "not_attempted" | "first_try" | "corrected" | "failed"
    summary_note: str = ""
) -> dict
# Commits atomically in SQLite with call_turns idempotency key (call_id, turn_id).

set_speech_mode(language: str, playback_speed: float) -> dict
# Switches hi-IN / mr-IN and 0.9x / 0.75x playback cadence dynamically.

preview_family_sms(consent_confirmed: bool) -> dict
# Generates and stores a concise 1-line synthetic family SMS preview only when verified + consented.
```

---

## Provider Reference & Free-Tier Limits

- **Sarvam AI (Optional Primary Indic Speech):** ₹100 non-expiring free trial credits on sign-up (~₹0.49/min STT, ~₹2–3/1k chars Bulbul TTS). [Sarvam STT](https://docs.sarvam.ai/api-reference/speech-to-text/transcribe) · [Sarvam TTS Stream](https://docs.sarvam.ai/api-reference/text-to-speech/stream)
- **Groq Free Tier (Zero-Card Cloud Fallback):** `whisper-large-v3-turbo` STT (20 RPM, 2,000 RPD, 8 hrs/day); tool-calling LLMs (`openai/gpt-oss-120b`, `qwen/qwen3.8-27b`) at 30 RPM, 1,000 RPD, **8,000 TPM** (requires compact ~350–450 token prompts).
- **Gemini 2.5 Flash Free Tier (Primary LLM + Vision OPD Uploader):** Native tool calling & multimodal Vision at **250,000 TPM**, ~10–15 RPM, 250–500 RPD.
- **`edge-tts` (Keyless Neural TTS Default/Fallback):** `hi-IN-SwaraNeural`, `hi-IN-MadhurNeural`, `mr-IN-AarohiNeural`, `mr-IN-ManoharNeural` with `rate="-10%"` (`0.9x`) and `rate="-25%"` (`0.75x`).
- **Local Machine Fallback:** `@ricky0123/vad-react` (Silero WASM in browser) + `faster-whisper` (`small`/`medium` on local NVIDIA RTX 3050 4 GB VRAM).
