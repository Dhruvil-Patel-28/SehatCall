# SehatCall v2.0 — Post-OPD Chronic-Care Voice Companion

> **Synthetic Hackathon Prototype** — Guarded Single-Agent Voice AI + Deterministic Clinical FSM + Pluggable Free-First STT/LLM/TTS Routers + Dual-Pane Phone Simulator & AI X-Ray.

---

## Architecture & Documentation
- [Architecture Specification](docs/sehatcall/architecture.md) · [System Diagram](docs/sehatcall/diagrams/system-architecture.png)
- [Blueprint Audit & Resolution Register](docs/sehatcall/blueprint-audit.md) · [FSM & Precedence Diagram](docs/sehatcall/diagrams/conversation-states.png)
- [Phased Build & Pilot Roadmap](docs/sehatcall/roadmap.md) · [Roadmap Diagram](docs/sehatcall/diagrams/rollout-roadmap.png)
- [Complete Product & Engineering Blueprint](sehatcall_complete_engineering_product_blueprint.md) · [Sequence Diagram](docs/sehatcall/diagrams/shared-phone-sequence.png)

---

## Quick Start (Runs 100% Free With Zero API Keys Required)

### 1. Backend (`FastAPI` + `SQLite WAL` + `Edge-TTS`)
```powershell
cd backend
uv sync --extra dev
uv run uvicorn main:app --host 127.0.0.1 --port 8000 --reload
```
*(Optional: copy `backend/.env.example` to `backend/.env` and add `GEMINI_API_KEY`, `GROQ_API_KEY`, or `SARVAM_API_KEY`—or enter them at runtime via the **API Keys** button in the top bar.)*

### 2. Frontend (`React + Vite + @ricky0123/vad-react`)
```powershell
cd frontend
npm install
npm run dev
```
Open **http://localhost:5173** in Chrome or Edge.

### 3. Run Automated Clinical & Safety Tests
```powershell
cd backend
uv run pytest -v
```
