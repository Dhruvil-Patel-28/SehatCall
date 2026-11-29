import { useState } from 'react';
import { KeyRound, X } from 'lucide-react';

interface ProviderModalProps {
  open: boolean;
  onClose: () => void;
  onSaved: () => void;
}

export function ProviderModal({ open, onClose, onSaved }: ProviderModalProps) {
  const [gemini, setGemini] = useState('');
  const [groq, setGroq] = useState('');
  const [sarvam, setSarvam] = useState('');
  const [saving, setSaving] = useState(false);

  if (!open) return null;

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    try {
      await fetch('/api/providers/config', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          gemini_api_key: gemini || undefined,
          groq_api_key: groq || undefined,
          sarvam_api_key: sarvam || undefined,
        }),
      });
      onSaved();
      onClose();
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40 p-4">
      <div className="w-full max-w-md rounded-2xl border border-[#D6E2DF] bg-white p-5 shadow-2xl">
        <div className="flex items-center justify-between border-b border-[#E5EEEC] pb-3">
          <div className="flex items-center gap-2">
            <KeyRound className="h-4 w-4 text-[#0B6E68]" />
            <h3 className="text-sm font-bold text-[#102421]">Optional Cloud Provider Keys (Session Only)</h3>
          </div>
          <button onClick={onClose} className="rounded-lg p-1 text-[#4F6B66] hover:bg-[#F3F7F6]">
            <X className="h-4 w-4" />
          </button>
        </div>

        <p className="mt-2.5 text-xs text-[#4F6B66]">
          SehatCall works out of the box with zero keys (Edge-TTS + deterministic engine). Paste free-tier keys below to activate live Gemini 2.5 Flash, Groq Whisper/LLM, or Sarvam Saaras/Bulbul in memory for this session.
        </p>

        <form onSubmit={handleSave} className="mt-3 space-y-3 text-xs">
          <label className="block">
            <span className="font-semibold text-[#102421]">GEMINI_API_KEY (Tool Calling + OPD Vision)</span>
            <input
              type="password"
              value={gemini}
              onChange={(e) => setGemini(e.target.value)}
              placeholder="AIza..."
              className="mt-1 w-full rounded-xl border border-[#C7D8D4] px-3 py-2 font-mono text-xs"
            />
          </label>
          <label className="block">
            <span className="font-semibold text-[#102421]">GROQ_API_KEY (Whisper Turbo STT + LLM Failover)</span>
            <input
              type="password"
              value={groq}
              onChange={(e) => setGroq(e.target.value)}
              placeholder="gsk_..."
              className="mt-1 w-full rounded-xl border border-[#C7D8D4] px-3 py-2 font-mono text-xs"
            />
          </label>
          <label className="block">
            <span className="font-semibold text-[#102421]">SARVAM_API_KEY (Optional Indic Saaras + Bulbul)</span>
            <input
              type="password"
              value={sarvam}
              onChange={(e) => setSarvam(e.target.value)}
              placeholder="sk_..."
              className="mt-1 w-full rounded-xl border border-[#C7D8D4] px-3 py-2 font-mono text-xs"
            />
          </label>
          <div className="flex justify-end gap-2 pt-2">
            <button type="button" onClick={onClose} className="rounded-xl border border-[#D6E2DF] px-3 py-1.5 font-semibold text-[#4F6B66]">
              Cancel
            </button>
            <button
              type="submit"
              disabled={saving}
              className="rounded-xl bg-[#0B6E68] px-4 py-1.5 font-semibold text-white hover:bg-[#095954]"
            >
              {saving ? 'Applying...' : 'Activate Keys'}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
