import { ShieldAlert, ShieldCheck, Wrench, Cpu, ArrowRight, Clock } from 'lucide-react';
import type { TurnTelemetry } from '../types/sehatcall';

interface AiXRayPanelProps {
  turns: TurnTelemetry[];
  activeCallId: string | null;
}

export function AiXRayPanel({ turns, activeCallId }: AiXRayPanelProps) {
  if (!activeCallId && turns.length === 0) {
    return (
      <div className="flex flex-col items-center justify-center rounded-2xl border border-dashed border-[#C7D8D4] bg-white/70 p-10 text-center">
        <Cpu className="mb-3 h-10 w-10 text-[#0B6E68]/60" />
        <h3 className="text-base font-semibold text-[#102421]">Live AI X-Ray Waiting for Call</h3>
        <p className="mt-1 max-w-md text-sm text-[#4F6B66]">
          Start an outbound call, simulated missed call, or offline replay on the left phone handset to inspect FSM transitions, active speech/AI providers, tool calls, safety verdicts, and per-stage latencies live.
        </p>
      </div>
    );
  }

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-[#D6E2DF] bg-white px-4 py-3">
        <div className="flex items-center gap-2">
          <span className="inline-block h-2.5 w-2.5 rounded-full bg-[#0B6E68]" />
          <span className="text-xs font-semibold uppercase tracking-wider text-[#4F6B66]">Active Session Trace</span>
          <code className="rounded bg-[#EFF5F3] px-2 py-0.5 text-xs font-semibold text-[#0B6E68]">
            {activeCallId || turns[0]?.call_id}
          </code>
        </div>
        <span className="text-xs text-[#4F6B66]">{turns.length} turn{turns.length === 1 ? '' : 's'} recorded</span>
      </div>

      {turns.length === 0 && (
        <div className="rounded-xl border border-[#D6E2DF] bg-white p-6 text-sm text-[#4F6B66]">
          Call connected with generic opening (<code className="font-mono text-xs">S1_GREETING_LANG_LOCK</code>). Speak or type a response on the phone simulator to trace the pipeline.
        </div>
      )}

      {[...turns].reverse().map((t) => (
        <div
          key={`${t.call_id}-${t.turn_id}-${t.response_id}`}
          className="rounded-2xl border border-[#D6E2DF] bg-white p-4 shadow-xs transition-all"
        >
          {/* Header Row */}
          <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[#EBF1EF] pb-3">
            <div className="flex flex-wrap items-center gap-2">
              <span className="rounded-md bg-[#E6F4F1] px-2 py-0.5 font-mono text-xs font-semibold text-[#0B6E68]">
                {t.turn_id}
              </span>
              <span className="rounded-md bg-[#EBF2FA] px-2 py-0.5 font-mono text-xs font-semibold text-[#1E4E8C]">
                {t.response_id}
              </span>
              <span className="inline-flex items-center gap-1 text-xs font-semibold text-[#102421]">
                <code className="rounded bg-[#F3F7F6] px-1.5 py-0.5">{t.fsm_state_before}</code>
                <ArrowRight className="h-3.5 w-3.5 text-[#0B6E68]" />
                <code className="rounded bg-[#E6F4F1] px-1.5 py-0.5 text-[#0B6E68]">{t.fsm_state_after}</code>
              </span>
            </div>

            <div className="flex flex-wrap items-center gap-1.5">
              {t.safety.blocked ? (
                <span className="inline-flex items-center gap-1 rounded-full bg-[#FEF2F2] px-2.5 py-0.5 text-xs font-semibold text-[#B91C1C]">
                  <ShieldAlert className="h-3.5 w-3.5" />
                  Guard Blocked ({t.safety.reason})
                </span>
              ) : (
                <span className="inline-flex items-center gap-1 rounded-full bg-[#E6F4F1] px-2.5 py-0.5 text-xs font-semibold text-[#0B6E68]">
                  <ShieldCheck className="h-3.5 w-3.5" />
                  Pre-TTS Guard Passed
                </span>
              )}
              {t.cached_replay && (
                <span className="rounded-full bg-amber-50 px-2 py-0.5 text-xs font-semibold text-amber-800">
                  Idempotent Replay
                </span>
              )}
            </div>
          </div>

          {/* Utterance & Reply */}
          <div className="mt-3 grid gap-3 md:grid-cols-2">
            <div className="rounded-xl bg-[#F7FAF9] p-3">
              <div className="text-[11px] font-semibold uppercase tracking-wider text-[#4F6B66]">Caller Input</div>
              <p className="mt-1 text-sm text-[#102421]">{t.transcript || <em>[silence / control event]</em>}</p>
              {t.normalizer_tags.length > 0 && (
                <div className="mt-2 flex flex-wrap gap-1">
                  {t.normalizer_tags.map((tag) => (
                    <span key={tag} className="rounded bg-[#EBF2FA] px-1.5 py-0.5 font-mono text-[11px] text-[#1E4E8C]">
                      {tag}
                    </span>
                  ))}
                </div>
              )}
            </div>
            <div className="rounded-xl bg-[#F4FBF9] p-3">
              <div className="flex items-center justify-between text-[11px] font-semibold uppercase tracking-wider text-[#0B6E68]">
                <span>Approved Bot Reply</span>
                <span>{t.language} · {t.playback_speed}x</span>
              </div>
              <p className="mt-1 text-sm font-medium text-[#102421]">{t.reply_text || <em>[stopped]</em>}</p>
            </div>
          </div>

          {/* Tool Calls */}
          {t.tool_calls.length > 0 && (
            <div className="mt-3 rounded-xl border border-[#DCE8E5] bg-[#FAFDFC] p-3">
              <div className="mb-1.5 flex items-center gap-1.5 text-xs font-semibold text-[#102421]">
                <Wrench className="h-3.5 w-3.5 text-[#0B6E68]" />
                Executed Backend Tool Calls ({t.tool_calls.length})
              </div>
              <div className="space-y-2">
                {t.tool_calls.map((tc, idx) => (
                  <div key={idx} className="rounded-lg bg-white p-2 font-mono text-xs border border-[#E5EEEC]">
                    <div className="font-semibold text-[#1E4E8C]">{tc.name}</div>
                    <div className="mt-0.5 text-[#4F6B66]">args: {JSON.stringify(tc.args)}</div>
                    <div className="mt-0.5 text-[#0B6E68]">result: {JSON.stringify(tc.result)}</div>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Providers & Stage Latency Footer */}
          <div className="mt-3 flex flex-wrap items-center justify-between gap-2 text-xs text-[#4F6B66]">
            <div className="flex flex-wrap items-center gap-1.5">
              <span className="rounded border border-[#D6E2DF] px-2 py-0.5 font-mono text-[11px]">
                STT: {t.providers.stt}
              </span>
              <span className="rounded border border-[#D6E2DF] px-2 py-0.5 font-mono text-[11px]">
                LLM: {t.providers.llm}
              </span>
              <span className="rounded border border-[#D6E2DF] px-2 py-0.5 font-mono text-[11px]">
                TTS: {t.providers.tts}
              </span>
              <span className="rounded border border-[#D6E2DF] px-2 py-0.5 font-mono text-[11px]">
                Auth: {t.verified_patient_id || 'UNVERIFIED'}
              </span>
            </div>
            <div className="inline-flex items-center gap-1 font-mono text-[11px] font-semibold text-[#102421]">
              <Clock className="h-3.5 w-3.5 text-[#0B6E68]" />
              STT {t.latency_ms.stt}ms | Guard {t.latency_ms.precedence + t.latency_ms.safety_guard}ms | LLM {t.latency_ms.llm}ms | TTS {t.latency_ms.tts}ms · Total {t.latency_ms.total}ms
            </div>
          </div>
        </div>
      ))}
    </div>
  );
}
