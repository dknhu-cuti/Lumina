I've read all 3 files carefully. Here is my full self-check before giving the answer.

---

## ✅ Self-Check Summary

**Cross-referencing all 3 docs, here is what Dev A is responsible for:**

---

## 🧑‍💻 Dev A — Complete Task Definition

### 🗂️ Files You Own (from `project_structure.md`)

| File | Purpose |
|---|---|
| `core/models.py` | **FIRST task. Must share with everyone before Hour 2.** All Pydantic data models the entire backend uses. |
| `core/enums.py` | All enums: FSMState, MapTheme, TherapyMethod, etc. |
| `agents/orchestrator.py` | The brain of the system. FSM + routing logic + `asyncio.gather()`. |
| `agents/echo_agent.py` | The player-facing LLM. Streaming output. Verifier rules embedded in system prompt. |
| `prompts/echo_system_prompt.txt` | Guardian persona text + the 7 Verifier constraint rules. |

**You do NOT touch:** `database.py`, `api/`, `db/`, `agents/sentiment_agent.py`, `agents/therapy_agent.py`, `agents/memory_agent.py`, `agents/map_agent.py`, `agents/referral_agent.py` — those belong to Dev B and Dev C.

---

### ⏱️ Task Breakdown by Hour

**Hour 0–1 (Setup):**
- Set up virtual env, install Python deps
- Create `.env` with `FAST_MODEL`, `PREMIUM_MODEL`, `GEMINI_API_KEY`, `DATABASE_URL`

**Hour 1–3 (Foundation — share output before moving on):**

**Task 1 — `core/models.py`** ← entire team blocks on this

Build these exact Pydantic models from architecture doc Section 1.1 and 1.2:
```
MessageEnvelope, PlayerMessage, EmotionAnalysis, TherapyDecision,
AgentResponse, MapCommand, ProfileUpdate, HotlineReferral,
VerificationResult, MemorySummary, StateTransition
```

**Task 2 — `core/enums.py`**
```
FSMState (9 states):
  REGISTRATION, ONBOARDING, CASUAL_CHAT, COMFORT_LIGHT,
  COMFORT_DEEP, CRISIS, STABILIZING, REFERRAL_OFFERED, REFERRAL_ACCEPTED

MapTheme: rainy, bit_sunny, normal, dark
MusicTrack: sad_that_tinh, sad_general, joy, normal, motivated
TherapyMethod: CBT, ACT, CASUAL_COMFORT
```

**Task 3 — `agents/orchestrator.py`** — The core routing brain

The Orchestrator must:
1. Hold current `FSMState` for each session
2. On every incoming `PlayerMessage`, evaluate which state it's in and call the right agents
3. Use **`asyncio.gather(sentiment_agent, memory_agent)`** — always parallel, never sequential
4. Fire `map_agent` as **`asyncio.create_task()`** — background, never blocks the chat response
5. Only call `therapy_agent` when `intensity >= 0.6`
6. Encode **all 14 state transitions** from Section 9.2, for example:
   - `CASUAL_CHAT → CRISIS` when `is_red_flag = True`
   - `CASUAL_CHAT → COMFORT_DEEP` when `intensity >= 0.6`
   - `COMFORT_DEEP → CASUAL_CHAT` when therapy resolved + player confirms
7. Log every state transition to `state_snapshots` (call `memory_agent` to store)
8. Add a `max_iterations = 10` guard to prevent infinite loops

**Hour 3–6:**

**Task 4 — `agents/echo_agent.py`** + `prompts/echo_system_prompt.txt`

- Use `PREMIUM_MODEL` (`Gemini 2.5 Pro` or `Claude Sonnet`)
- Implement **token streaming**: `async for token in ...` — yield each token to FastAPI SSE
- Accepts: `{ instruction, tone, therapy_decision?, evidence[]?, conversation_history[] }`
- Returns: streaming `AgentResponse { text, tone, intent }`
- **No standalone VerifierAgent class.** Embed these 7 rules into the system prompt:
  1. NEVER use harmful, offensive, or triggering language
  2. NEVER diagnose or offer medical/psychiatric advice
  3. ALWAYS maintain warm, empathetic tone — not clinical
  4. CBT mode: use only provided evidence, never make up events
  5. ACT mode: validate without rebuttal, defuse attachment
  6. CRISIS state: NEVER ask "why" — only "what" and "how"
  7. Keep every response under 120 words

**Hour 6–8:**

**Task 5 — Onboarding flow** (inside `orchestrator.py`, `ONBOARDING` state)

- Ask required fields one by one: `gender`, `age`, `preferred_pronoun`, `self_description`
- After each answer → call `memory_agent.write_profile_update()`
- Check `target_info_checklist` against required fields
- Auto-transition to `CASUAL_CHAT` when all 4 required fields are collected
- In `CASUAL_CHAT`: detect inferred info from conversation → call `memory_agent` to store (for `hobbies`, `education_status`, etc.)

**Hour 8–10 (Integration test with Dev C):**
- Full end-to-end test: signup → session → send message → get response
- Latency test: time-to-first-token must be ≤ 1.5s
- SSE streaming test: tokens arrive incrementally
- Embedded Verifier test: send a borderline message → Echo Agent self-corrects

---

### 🔑 Key Rule to Remember
> Your `core/models.py` and `core/enums.py` are the **team's shared contract**. Everything Dev B and Dev C writes will `import` from your models. If you define field names wrong here, the entire pipeline breaks. Write these first, test them, then ping the team.