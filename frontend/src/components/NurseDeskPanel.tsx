import { AlertTriangle, CalendarClock, CheckCircle2, ClipboardList, MessageSquare, Users } from 'lucide-react';
import type { CallbackRequest, CallLog, NurseTicket, PatientRecord } from '../types/sehatcall';

interface NurseDeskPanelProps {
  tickets: NurseTicket[];
  callbacks: CallbackRequest[];
  calls: CallLog[];
  patients: PatientRecord[];
  familyMessages: { msg_id: string; recipient_label: string; preview_text: string; created_at: string }[];
  onTicketStatus: (ticketId: string, status: 'acknowledged' | 'resolved') => void;
  onStartPatientCall: (lineId: string, language: 'hi-IN' | 'mr-IN') => void;
}

export function NurseDeskPanel({
  tickets,
  callbacks,
  calls,
  patients,
  familyMessages,
  onTicketStatus,
  onStartPatientCall,
}: NurseDeskPanelProps) {
  return (
    <div className="space-y-5">
      {/* Escalation Queue */}
      <section className="rounded-2xl border border-[#D6E2DF] bg-white p-4">
        <div className="mb-3 flex items-center justify-between">
          <div className="flex items-center gap-2">
            <AlertTriangle className="h-4 w-4 text-[#B45309]" />
            <h3 className="text-sm font-bold text-[#102421]">Nurse Escalation Queue ({tickets.length})</h3>
          </div>
          <span className="rounded-full bg-amber-50 px-2.5 py-0.5 text-[11px] font-semibold text-[#B45309]">
            Simulated Queue · 24h Episode Dedup
          </span>
        </div>

        {tickets.length === 0 ? (
          <p className="text-sm text-[#4F6B66]">No escalations flagged yet. Routine calls stay silent (Tier 2 anti-alert-fatigue).</p>
        ) : (
          <div className="space-y-2.5">
            {tickets.map((t) => (
              <div
                key={t.ticket_id}
                className={`rounded-xl border p-3 ${
                  t.severity === 'tier_0_emergency'
                    ? 'border-red-200 bg-[#FEF2F2]'
                    : 'border-amber-200 bg-[#FFFDF7]'
                }`}
              >
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex flex-wrap items-center gap-2">
                    <span
                      className={`rounded-full px-2 py-0.5 text-[11px] font-bold uppercase ${
                        t.severity === 'tier_0_emergency'
                          ? 'bg-[#B91C1C] text-white'
                          : 'bg-[#B45309] text-white'
                      }`}
                    >
                      {t.severity.replace('_', ' ')}
                    </span>
                    <span className="font-mono text-xs font-semibold text-[#102421]">{t.ticket_id}</span>
                    <span className="text-xs font-semibold text-[#102421]">
                      {t.patient_name || `Unverified (${t.line_id})`}
                    </span>
                    <span className="rounded bg-white/80 px-1.5 py-0.5 font-mono text-[11px] text-[#4F6B66]">
                      {t.reason}
                    </span>
                  </div>
                  <div className="flex items-center gap-1.5">
                    {t.status === 'queued' && (
                      <button
                        onClick={() => onTicketStatus(t.ticket_id, 'acknowledged')}
                        className="rounded-lg border border-[#0B6E68] bg-white px-2.5 py-1 text-xs font-semibold text-[#0B6E68] hover:bg-[#E6F4F1]"
                      >
                        Acknowledge
                      </button>
                    )}
                    {t.status !== 'resolved' ? (
                      <button
                        onClick={() => onTicketStatus(t.ticket_id, 'resolved')}
                        className="rounded-lg bg-[#0B6E68] px-2.5 py-1 text-xs font-semibold text-white hover:bg-[#095954]"
                      >
                        Resolve
                      </button>
                    ) : (
                      <span className="inline-flex items-center gap-1 text-xs font-semibold text-[#0B6E68]">
                        <CheckCircle2 className="h-3.5 w-3.5" /> Resolved
                      </span>
                    )}
                  </div>
                </div>
                <p className="mt-1.5 text-sm text-[#102421]">{t.summary}</p>
                {t.clinical_tags.length > 0 && (
                  <div className="mt-1.5 flex flex-wrap gap-1">
                    {t.clinical_tags.map((tag) => (
                      <span key={tag} className="rounded bg-white px-1.5 py-0.5 font-mono text-[10px] text-[#4F6B66] border border-[#E2ECE9]">
                        {tag}
                      </span>
                    ))}
                  </div>
                )}
              </div>
            ))}
          </div>
        )}
      </section>

      {/* Callback Requests + Family SMS */}
      <div className="grid gap-4 md:grid-cols-2">
        <section className="rounded-2xl border border-[#D6E2DF] bg-white p-4">
          <div className="mb-2.5 flex items-center gap-2">
            <CalendarClock className="h-4 w-4 text-[#1E4E8C]" />
            <h3 className="text-sm font-bold text-[#102421]">Shared-Phone Callbacks ({callbacks.length})</h3>
          </div>
          {callbacks.length === 0 ? (
            <p className="text-xs text-[#4F6B66]">No callback windows requested yet.</p>
          ) : (
            <div className="space-y-2">
              {callbacks.map((cb) => (
                <div key={cb.request_id} className="rounded-xl bg-[#F7FAF9] p-2.5 text-xs">
                  <div className="flex items-center justify-between font-semibold text-[#102421]">
                    <span>{cb.line_id} ({cb.caller_relation})</span>
                    <span className="rounded bg-[#EBF2FA] px-1.5 py-0.5 text-[#1E4E8C]">{cb.status}</span>
                  </div>
                  <div className="mt-1 font-mono text-[11px] text-[#0B6E68]">{cb.requested_for_ist}</div>
                </div>
              ))}
            </div>
          )}
        </section>

        <section className="rounded-2xl border border-[#D6E2DF] bg-white p-4">
          <div className="mb-2.5 flex items-center gap-2">
            <MessageSquare className="h-4 w-4 text-[#0B6E68]" />
            <h3 className="text-sm font-bold text-[#102421]">Opted-In Family SMS Log ({familyMessages.length})</h3>
          </div>
          {familyMessages.length === 0 ? (
            <p className="text-xs text-[#4F6B66]">No family SMS previews triggered yet.</p>
          ) : (
            <div className="space-y-2">
              {familyMessages.map((m) => (
                <div key={m.msg_id} className="rounded-xl bg-[#F4FBF9] p-2.5 text-xs">
                  <div className="font-semibold text-[#0B6E68]">To: {m.recipient_label}</div>
                  <p className="mt-0.5 text-[#102421]">{m.preview_text}</p>
                </div>
              ))}
            </div>
          )}
        </section>
      </div>

      {/* Longitudinal Call Outcomes */}
      <section className="rounded-2xl border border-[#D6E2DF] bg-white p-4">
        <div className="mb-3 flex items-center gap-2">
          <ClipboardList className="h-4 w-4 text-[#0B6E68]" />
          <h3 className="text-sm font-bold text-[#102421]">Persisted Call Outcomes ({calls.length})</h3>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-[#E5EEEC] text-[#4F6B66]">
                <th className="py-2 pr-3">Call / Line</th>
                <th className="py-2 pr-3">Patient</th>
                <th className="py-2 pr-3">Status</th>
                <th className="py-2 pr-3">Teach-Back</th>
                <th className="py-2">Summary</th>
              </tr>
            </thead>
            <tbody>
              {calls.slice(0, 12).map((c) => (
                <tr key={c.call_id} className="border-b border-[#F1F6F5]">
                  <td className="py-2 pr-3 font-mono text-[11px]">{c.line_id}</td>
                  <td className="py-2 pr-3 font-medium">{c.patient_name || 'Unverified'}</td>
                  <td className="py-2 pr-3">
                    <span className="rounded bg-[#F3F7F6] px-1.5 py-0.5 font-mono text-[11px]">{c.call_status}</span>
                  </td>
                  <td className="py-2 pr-3 font-mono text-[11px] text-[#0B6E68]">{c.teach_back_status}</td>
                  <td className="py-2 text-[#4F6B66]">{c.summary_note || c.adherence_status}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      {/* Synthetic Patient Records */}
      <section className="rounded-2xl border border-[#D6E2DF] bg-white p-4">
        <div className="mb-3 flex items-center gap-2">
          <Users className="h-4 w-4 text-[#0B6E68]" />
          <h3 className="text-sm font-bold text-[#102421]">Synthetic Patient Profiles ({patients.length})</h3>
        </div>
        <div className="grid gap-3 md:grid-cols-2">
          {patients.map((p) => (
            <div key={p.patient_id} className="rounded-xl border border-[#E5EEEC] bg-[#FAFDFC] p-3 text-xs">
              <div className="flex items-start justify-between gap-2">
                <div>
                  <div className="font-bold text-[#102421]">
                    {p.name} ({p.age}y) · <span className="font-mono text-[#0B6E68]">{p.patient_id}</span>
                  </div>
                  <div className="mt-0.5 text-[#4F6B66]">
                    Line: <code className="font-mono">{p.line_id}</code> · {p.preferred_language} · {p.source}
                  </div>
                </div>
                <button
                  onClick={() => onStartPatientCall(p.line_id, p.preferred_language)}
                  className="rounded-lg bg-[#0B6E68] px-2.5 py-1 text-[11px] font-semibold text-white hover:bg-[#095954]"
                >
                  Call Line
                </button>
              </div>
              <div className="mt-2 flex flex-wrap gap-1">
                {p.medicines.map((m, idx) => (
                  <span key={idx} className="rounded bg-white px-2 py-0.5 border border-[#D6E2DF] text-[#102421]">
                    {m.generic_name} ({m.days_left}d left)
                  </span>
                ))}
              </div>
              {p.latest_lab && (
                <div className="mt-1.5 text-[#4F6B66]">
                  Lab: {p.latest_lab.test_name} {p.latest_lab.previous_value} → <strong>{p.latest_lab.current_value} {p.latest_lab.unit}</strong>
                </div>
              )}
            </div>
          ))}
        </div>
      </section>
    </div>
  );
}
