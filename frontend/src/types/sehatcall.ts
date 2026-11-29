export type VoiceMode = 'vad' | 'ptt' | 'text';

export interface LineInfo {
  line_id: string;
  callers: string;
  profile_count: number;
  default_language: 'hi-IN' | 'mr-IN';
  shared_owner: string;
}

export interface Medicine {
  id?: number;
  generic_name: string;
  dosage_text: string;
  visual_cue_hi: string;
  visual_cue_mr: string;
  meal_anchor_hi: string;
  meal_anchor_mr: string;
  days_left: number;
  fasting_hypoglycemia_risk: boolean;
}

export interface LabResult {
  test_name: string;
  previous_value: string;
  current_value: string;
  unit: string;
  trend: string;
  plain_hi: string;
  plain_mr: string;
  measured_at?: string;
}

export interface PatientRecord {
  patient_id: string;
  name: string;
  aliases?: string[];
  age: number;
  gender: string;
  preferred_language: 'hi-IN' | 'mr-IN';
  line_id: string;
  shared_phone_owner: string;
  preferred_callback_window: string;
  conditions: string[];
  next_opd_date_iso: string;
  next_opd_date_display: string;
  nearest_jan_aushadhi: string;
  source: string;
  medicines: Medicine[];
  latest_lab: LabResult | null;
}

export interface ToolCallTrace {
  name: string;
  args: Record<string, unknown>;
  result: Record<string, unknown>;
}

export interface TurnTelemetry {
  call_id: string;
  turn_id: string;
  response_id: string;
  transcript: string;
  reply_text: string;
  language: 'hi-IN' | 'mr-IN';
  playback_speed: number;
  fsm_state_before: string;
  fsm_state_after: string;
  verified_patient_id: string | null;
  caller_role: string;
  teach_back_status: string;
  providers: {
    stt: string;
    llm: string;
    tts: string;
  };
  normalizer_tags: string[];
  tool_calls: ToolCallTrace[];
  safety: {
    blocked: boolean;
    reason: string;
  };
  latency_ms: {
    stt: number;
    precedence: number;
    llm: number;
    safety_guard: number;
    tts: number;
    total: number;
  };
  family_sms_preview: string | null;
  audio_b64: string | null;
  audio_mime: string;
  cached_replay?: boolean;
}

export interface NurseTicket {
  ticket_id: string;
  call_id: string;
  patient_id: string | null;
  patient_name: string | null;
  line_id: string;
  reason: string;
  severity: 'tier_0_emergency' | 'tier_1_nurse_24h' | 'tier_2_next_opd';
  status: 'queued' | 'acknowledged' | 'resolved';
  clinical_tags: string[];
  summary: string;
  episode_seq: number;
  created_at: string;
  updated_at: string;
}

export interface CallbackRequest {
  request_id: string;
  call_id: string;
  line_id: string;
  patient_id: string | null;
  requested_for_ist: string;
  caller_relation: string;
  note: string;
  status: string;
  created_at: string;
}

export interface CallLog {
  call_id: string;
  line_id: string;
  direction: string;
  caller_role: string;
  verified_patient_id: string | null;
  patient_name: string | null;
  language: string;
  playback_speed: number;
  current_state: string;
  call_status: string;
  adherence_status: string;
  missed_days: number;
  teach_back_status: string;
  summary_note: string;
  started_at: string;
}

export interface ReplayScenario {
  id: string;
  title: string;
  line_id: string;
  direction: string;
  language: 'hi-IN' | 'mr-IN';
  turns: { text: string }[];
}

export interface ProviderStatus {
  stt: Record<string, boolean>;
  llm: Record<string, boolean>;
  tts: Record<string, boolean>;
  vision: Record<string, boolean>;
}
