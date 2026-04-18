# 🏆 Hackathon Plan — Thấu Cảm (Empathy) System
> **Team size:** 4 people | **Backend deadline:** 1 day | **Stack:** Python (ADK/LangGraph) + PostgreSQL + Unity  
> **Latency Target:** Time-to-first-token ≤ 1.5s (see [Architecture §10 — Optimization](empathy_system_architecture.md#10-optimization--latency-mitigation))

---

## 👥 Team Roles

| # | Role | Responsibilities |
|---|---|---|
| **Dev A** | 🤖 Agent Engineer 1 | Orchestrator Agent, Echo Agent, Verifier Agent |
| **Dev B** | 🤖 Agent Engineer 2 | Sentiment Agent, Therapy Agent, Memory Agent, Referral Agent, Map Agent |
| **Dev C** | 🗄️ Database Engineer | DB schema, API endpoints (FastAPI), Auth (Sign Up / Sign In) |
| **Dev D** | 🎮 Unity Developer | Game engine, UI, Map rendering, Music/FX, API integration with backend |

---

## 📅 Day 1 — Backend Complete (Target: ~10–12 hours)

> Goal: All agents running, DB connected, REST API up, integration-tested between agents.

---

### ⏰ Hour 0–1 | Kickoff & Setup (ALL)

| Task | Who | Done? |
|---|---|---|
| Clone repo, set up virtual env, install deps (google-adk / langchain / openai) | A + B | `[ ]` |
| Create `.env` với API keys (Gemini/OpenAI, DB URL) | A | `[ ]` |
| Init PostgreSQL DB, run migration script | C | `[ ]` |
| Set up FastAPI project skeleton (`main.py`, router files) | C | `[ ]` |
| Unity: Set up project, import packages (REST client, TextMeshPro) | D | `[ ]` |

---

### ⏰ Hour 1–3 | Core Infrastructure

#### Dev A — Orchestrator + Message Envelope
- `[ ]` Define `MessageEnvelope` dataclass (message_id, timestamp, source_agent, target_agent, player_id, session_id, payload_type, payload, metadata)
- `[ ]` Implement `OrchestratorAgent` class with FSM state machine:
  - States: `REGISTRATION → ONBOARDING → CASUAL_CHAT → COMFORT_LIGHT → COMFORT_DEEP → CRISIS → STABILIZING → REFERRAL_OFFERED → REFERRAL_ACCEPTED`
- `[ ]` Implement state transition logic + routing table (which agent to call per state)
- `[ ]` ⚡ **OPTIMIZATION:** Implement `asyncio.gather()` for Sentiment + Memory parallel fan-out
- `[ ]` ⚡ **OPTIMIZATION:** Map Agent runs as `asyncio.create_task()` — fire-and-forget, never blocks chat response

#### Dev B — Sentiment Agent
- `[ ]` Implement `SentimentAgent` class
- `[ ]` ⚡ **OPTIMIZATION:** Use **fast/cheap model** (`Gemini 2.0 Flash` / `GPT-4o-mini`) — target ≤ 0.3s latency
- `[ ]` Integrate Plutchik 8-emotion classifier (prompt-based, structured JSON output)
- `[ ]` Red-flag keyword detector (regex + LLM double-check)
- `[ ]` Cognitive distortion classifier (labeling, catastrophizing, overgeneralization, etc.)
- `[ ]` Output: `EmotionAnalysis` payload

#### Dev C — Database Schema + Auth
- `[ ]` Run full schema migration: `player_profiles`, `daily_memories`, `emotion_analyses`, `therapy_sessions`, `referral_history`, `state_snapshots`
- `[ ]` `POST /auth/signup` — create player, return `user_id`
- `[ ]` `POST /auth/signin` — validate credentials, return player profile
- `[ ]` `POST /session/start` — create session, return `session_id`

#### Dev D — Unity Setup
- `[ ]` Set up main scene: forest map, player UI panel, chat bubble system
- `[ ]` Implement HTTP client utility class (`ApiClient.cs`)
- `[ ]` Build Sign Up / Sign In UI screens and wire to `POST /auth/signup` and `/auth/signin`

---

### ⏰ Hour 3–6 | Agent Implementation

#### Dev A — Echo Agent (with Embedded Verifier)
- `[ ]` Implement `EchoAgent` class with persona prompt (warm, empathetic guardian)
  - Accepts: `{ instruction, tone, therapy_decision?, evidence[]?, conversation_history[] }`
  - ⚡ **OPTIMIZATION:** Use **premium model** (`Gemini 2.5 Pro` / `Claude Sonnet`) — only this agent needs high quality
  - ⚡ **OPTIMIZATION:** Implement **streaming output** (`async for token in ...`) — yield tokens to FastAPI SSE
- `[ ]` ⚡ **OPTIMIZATION — Verifier Fusion:** Embed Verifier rules directly into Echo Agent's **System Prompt** as hard constraints:
  1. NEVER use harmful, offensive, or triggering language
  2. NEVER diagnose or offer medical/psychiatric advice
  3. ALWAYS maintain warm, empathetic tone — not clinical
  4. If CBT mode: follow guided_prompt exactly, don't invent evidence
  5. If ACT mode: validate without rebuttal, defuse attachment
  6. NEVER ask "why" during crisis states
  7. Keep responses under 120 words
- `[ ]` ~~Standalone VerifierAgent~~ → moved to **offline audit tool** (not in real-time hot path)

#### Dev B — Therapy Agent + Memory Agent + Map Agent
- `[ ]` Implement `TherapyAgent`:
  - ⚡ **OPTIMIZATION:** Use **fast model** (`Gemini 2.0 Flash`) — target ≤ 0.5s
  - ⚡ **OPTIMIZATION:** Only invoked when `intensity ≥ 0.6` — skipped entirely in `CASUAL_CHAT`
  - CBT path: distortion detected → fetch counter-evidence → challenge thought
  - ACT path: unchangeable reality → validate + defuse
  - Returns `TherapyDecision { method, rationale, guided_prompt, evidence_refs }`
- `[ ]` Implement `MemoryAgent`:
  - `write_profile_update(player_id, field, value, confidence, source)`
  - `query_context(player_id, type)` — missing_fields, recent_topics, counter_evidence, comfort_topics
  - `write_therapy_session(...)`, `write_daily_summary(...)`
- `[ ]` Implement `MapAgent`:
  - ⚡ **OPTIMIZATION:** **Pure Python logic — NO LLM call** (lookup table + rules), latency ~0.01s
  - Emotion → theme mapping table
  - Time-of-day overlay rules
  - Returns `MapCommand { map_theme, music_track, effects[] }`

#### Dev C — Core API Endpoints
- `[ ]` ⚡ `POST /chat/stream` — **SSE streaming endpoint**: receives `PlayerMessage`, triggers Orchestrator pipeline, streams `AgentResponse` token-by-token, then sends final `MapCommand`
- `[ ]` `POST /chat` — fallback non-streaming endpoint (for testing / Postman)
- `[ ]` `GET /player/{player_id}/profile` — fetch full player profile
- `[ ]` `PATCH /player/{player_id}/profile` — update profile field
- `[ ]` `GET /player/{player_id}/map-state` — returns current `MapCommand` for game engine

#### Dev D — Unity Chat UI + Map
- `[ ]` Build chat UI: scrollable message list, input field, send button
- `[ ]` ⚡ **OPTIMIZATION:** Wire to `POST /chat/stream` (SSE) — display tokens as they arrive (typewriter effect)
- `[ ]` ⚡ **OPTIMIZATION — UX Illusion:** While waiting for first token (~1s), show Guardian animation: *"Đang lắng nghe..."* with sparkle particles
- `[ ]` Implement map theme switcher: `rainy / bit_sunny / normal / dark` — smooth lerp transition (0.5s shader blend)
- `[ ]` Implement music tracks: `sad_general / sad_that_tinh / joy / normal / motivated`

---

### ⏰ Hour 6–8 | Referral Agent + Onboarding Flow

#### Dev A — Onboarding Flow
- `[ ]` Implement onboarding question sequence in Orchestrator (`ONBOARDING` state)
- `[ ]` Define **Target Info Checklist** logic — track collected vs. missing fields
- `[ ]` Auto-transition to `CASUAL_CHAT` when all required fields collected
- `[ ]` Profile extraction loop: detect implicit info in casual chat → call MemoryAgent

#### Dev B — Referral Agent
- `[ ]` Implement `ReferralAgent`:
  - Stabilization phase: validate emotion, never ask "why", bridge to comfort topics
  - `get_comfort_topics(player_id)` → from Memory Agent
  - Returns `{ stabilization_prompt, stabilized: bool, strategy }`
- `[ ]` Hotline Center lookup (mock API hoặc hardcode danh sách trung tâm tư vấn VN)
- `[ ]` Returns `HotlineReferral { trigger_reason, stabilized, suggested_centers }`

#### Dev C — Supporting Endpoints
- `[ ]` `POST /player/{player_id}/referral` — log referral event
- `[ ]` `GET /centers` — return list of counseling centers (mock)
- `[ ]` `POST /player/{player_id}/session-end` — trigger daily memory summarization
- `[ ]` State snapshot logger: auto-log on every FSM transition

#### Dev D — Special States in Unity
- `[ ]` Night overlay (23:00–05:00): glowing mushrooms + fireflies effect
- `[ ]` Crisis UI: special calming color palette, gentle animations
- `[ ]` Referral screen: display counseling center cards with name + phone

---

### ⏰ Hour 8–10 | Integration Testing

| Test | Who | Done? |
|---|---|---|
| End-to-end: Sign up → Onboarding → Casual chat → EmotionAnalysis → Reply | A + C | `[ ]` |
| ⚡ Latency test: casual chat message → measure time-to-first-token (target ≤ 1.5s) | A + C | `[ ]` |
| Therapy path test: send message with "tui là kẻ vô dụng" → CBT flow fires | A + B | `[ ]` |
| Crisis path test: "không muốn sống nữa" → CRISIS state → Referral Agent activates | B | `[ ]` |
| Map update test: emotion change → MapCommand received by Unity → theme switches | B + D | `[ ]` |
| SSE streaming test: tokens arrive incrementally in Unity chat bubble | A + D | `[ ]` |
| Embedded Verifier test: Echo Agent refuses harmful content via system prompt constraints | A | `[ ]` |
| Auth test: signup → signin → session start | C | `[ ]` |

---

### ⏰ Hour 10–12 | Buffer / Bug Fix / Polish

- `[ ]` Fix any broken integration points
- `[ ]` Add loading states in Unity UI
- `[ ]` Add error handling / fallback responses in agents
- `[ ]` Write quick Postman collection for live demo
- `[ ]` Prepare demo script (which messages to type for each flow)

---

## 📅 Day 2 — Polish + Demo Prep

> Goal: Demo-ready, smooth UX, presentation slides ready.

| Time | Task | Who |
|---|---|---|
| Morning | Full demo run-through, find and fix last bugs | ALL |
| Morning | Add final visual polish to Unity (particles, transitions) | D |
| Morning | Tune LLM prompts for better response quality | A + B |
| Afternoon | Prepare slide deck (problem → solution → architecture → demo) | ALL |
| Afternoon | Rehearse pitch and live demo 3x | ALL |
| Before submission | Record demo video backup (in case live demo fails) | D |

---

## 🔌 API Contract (Dev C publishes, Dev A/B/D consume)

| Method | Endpoint | Body | Response |
|---|---|---|---|
| POST | `/auth/signup` | `{ gmail, password, username }` | `{ user_id }` |
| POST | `/auth/signin` | `{ gmail, password }` | `PlayerProfile` |
| POST | `/session/start` | `{ player_id }` | `{ session_id }` |
| POST | ⚡ `/chat/stream` | `{ player_id, session_id, text, input_mode }` | **SSE stream:** `{type:token,text}` → `{type:map_command,data}` → `{type:done}` |
| POST | `/chat` | `{ player_id, session_id, text, input_mode }` | `{ agent_response, map_command? }` (fallback, non-streaming) |
| GET | `/player/:id/profile` | — | `PlayerProfile` |
| PATCH | `/player/:id/profile` | `ProfileUpdate` | `{ success }` |
| GET | `/player/:id/map-state` | — | `MapCommand` |
| GET | `/centers` | — | `CenterInfo[]` |
| POST | `/player/:id/referral` | `ReferralLog` | `{ success }` |
| POST | `/player/:id/session-end` | `{ session_id }` | `{ summary }` |

---

## ⚠️ Risk Register

| Risk | Likelihood | Mitigation |
|---|---|---|
| LLM latency too slow for real-time chat | Medium | ⚡ SSE streaming + parallel agents + tiered models (see Architecture §10) |
| Orchestrator FSM gets into infinite loop | Medium | Add max_iterations guard (≤ 10 per turn) |
| Sentiment Agent misclassifies red flags | High | Use conservative threshold + keyword fallback |
| Unity ↔ Backend desync on map state | Low | Poll `/map-state` every 5s as fallback |
| Echo Agent generates unsafe content | Low | Verifier rules embedded in System Prompt + offline audit logs |

---

## ✅ Definition of Done (for Day 1 backend)

- [ ] Player can sign up, sign in
- [ ] Player can chat and receive contextual responses from Echo Agent
- [ ] Sentiment Agent classifies every message
- [ ] FSM transitions correctly between at least: `ONBOARDING → CASUAL_CHAT → COMFORT_DEEP → CASUAL_CHAT`
- [ ] Crisis flow activates on red-flag keywords
- [ ] ⚡ Verifier rules embedded in Echo Agent's system prompt (no standalone Verifier in hot path)
- [ ] Memory Agent persists profile data to DB
- [ ] ⚡ `/chat/stream` endpoint returns SSE tokens — time-to-first-token ≤ 1.5s
- [ ] ⚡ Sentiment + Memory run in parallel via `asyncio.gather()`
- [ ] ⚡ Map Agent runs as background task (non-blocking)
- [ ] Unity displays streaming chat + switches map themes based on SSE events

---

## ⚡ Optimization Cheat Sheet (Quick Reference)

| Strategy | What | Impact |
|---|---|---|
| **Parallel Fan-Out** | `asyncio.gather(sentiment, memory)` | -0.5s per turn |
| **Verifier Fusion** | Embed Verifier rules into Echo Agent System Prompt | -1.5s per turn, no rewrite loop |
| **Tiered Models** | Flash models for Sentiment/Therapy, Pro for Echo only | -1.0s per turn |
| **SSE Streaming** | `/chat/stream` endpoint, token-by-token delivery | First token at ~1.0s |
| **Map Background** | `asyncio.create_task(map_agent)` — never blocks chat | -0.3s per turn |
| **UX Illusion** | "Đang lắng nghe..." animation during pre-processing | Perceived wait ~0s |
| **Therapy Skip** | Don't invoke Therapy Agent in `CASUAL_CHAT` state | -1.5s on most turns |

> **Before optimization:** ~6–8s per turn ❌  
> **After optimization:** ~1.0–1.5s to first token ✅

---

> 💬 **Nhớ:** communicate blockers ngay lập tức. Nếu stuck quá 30 phút → hỏi teammate hoặc simplify. Mục tiêu là **có demo chạy được**, không phải perfect code.
