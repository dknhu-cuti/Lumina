# ⚡ Vibe Coding Strategy Guide — Thấu Cảm Hackathon
> **For:** All 4 team members | **Read this before opening your IDE**

---

## 🧠 What is "Vibe Coding" in a Hackathon context?

Vibe coding = You are the **architect and decision-maker**. The AI is your **junior developer who codes extremely fast but needs clear instructions**. Your job is NOT to code manually. Your job is to:
1. Give the AI the right context
2. Tell it EXACTLY what to build
3. Review, test, and redirect it when it goes wrong

If you prompt vaguely → you get vague code → you waste time fixing it.  
If you prompt precisely → you get working code → you move to the next task.

---

## 📁 Step 1 — Workspace Setup (Everyone does this, ~10 min)

### Your folder structure:
```
your_name_module/
├── context/
│   ├── empathy_system_architecture.md   ← copy from shared folder
│   ├── hackathon_plan.md                ← copy from shared folder
│   └── my_task.md                       ← YOU CREATE THIS (see Step 2)
├── src/
│   └── (your code goes here)
├── tests/
│   └── (your tests go here)
└── .env                                 ← API keys, model config
```

> **Why put the docs in a `context/` folder?**  
> When you prompt the AI, you can say *"Read context/empathy_system_architecture.md first"* and it has everything it needs. No repeated explaining.

---

## 📝 Step 2 — Write Your `my_task.md` (Everyone does this, ~15 min)

This is the most important step. Before prompting, you write a short file that defines YOUR scope. This prevents you from accidentally building what someone else is building.

**Template — copy this and fill it in:**

```markdown
# My Task — [Your Name]

## My Role
[Dev A / Dev B / Dev C / Dev D]

## What I Own (My Agents / Components)
- [list the specific agents or components you are responsible for]

## What I DO NOT Touch
- [list what belongs to other members — very important]

## My Interfaces (What I receive and what I return)
- INPUT: [what data comes into my code, from whom]
- OUTPUT: [what data my code produces, for whom]

## The 4 Pre-Code Rules I follow
1. Sentiment + Memory always run with asyncio.gather (if I am Dev A/B)
2. No VerifierAgent class — rules live in EchoAgent System Prompt
3. Sentiment/Therapy use FAST_MODEL, Echo uses PREMIUM_MODEL
4. Map Agent = Python dictionary, zero LLM calls

## My Definition of Done for Day 1
- [ ] [specific checkbox for each deliverable]
```

---

## 🤖 Step 3 — The Master Opening Prompt (Use this every time you start a new chat)

Copy this template and fill in your role section:

```
You are a senior Python developer helping me build a multi-agent AI system 
for a hackathon. We are building the "Thấu Cảm" (Empathy) healing game backend.

CONTEXT FILES — read these first before writing any code:
- empathy_system_architecture.md: full system design, agent specs, data types, 
  FSM states, database schema, and optimization strategies (Section 10)
- hackathon_plan.md: team task breakdown, API contract, timeline

MY ROLE: [Dev A / Dev B / Dev C / Dev D]
MY TASK TODAY: [paste your my_task.md content here]

MANDATORY CODING RULES (non-negotiable):
1. All async functions, use asyncio throughout
2. Sentiment Agent and Memory Agent calls always use asyncio.gather() — NEVER sequential
3. Map Agent = pure Python dict lookup, absolutely zero LLM calls
4. EchoAgent system prompt must include the 7 Verifier constraint rules embedded
5. Use FAST_MODEL env var for Sentiment/Therapy, PREMIUM_MODEL for Echo
6. All agent outputs must match the exact payload types in the architecture doc
7. Use FastAPI + Pydantic models for all API endpoints

TECH STACK: Python 3.11+, FastAPI, asyncio, PostgreSQL (asyncpg), 
            python-dotenv, openai/google-generativeai SDK

Do not start coding yet. First, confirm you understand my task and 
ask me any clarifying questions before we begin.
```

---

## 💬 Step 4 — How to Prompt Effectively (The Prompting Patterns)

### Pattern A — "Build me one thing at a time"
❌ Bad: *"Build all my agents"*  
✅ Good: *"Build the SentimentAgent class first. It takes a PlayerMessage string and returns an EmotionAnalysis object with these exact fields: [paste from architecture doc]. Use FAST_MODEL."*

---

### Pattern B — "Test before moving on"
After each agent is built, prompt:  
*"Now write a simple test for this. Call it with the input 'tui buồn quá' and print the output. I'll run it and paste the result back."*  
Then paste the result → AI fixes it → then move to the next task.

---

### Pattern C — "Interface-first, not implementation-first"
Before building any agent, ask the AI to define the input/output types first:  
*"Before coding the Therapy Agent, define the Pydantic models for TherapyDecision and the input types. Show me only the models, no logic yet."*  
This catches mismatches with other members' code early.

---

### Pattern D — "Show me, don't tell me"
When something is broken:  
❌ Bad: *"Fix the error"*  
✅ Good: *"Here is the error: [paste full traceback]. Here is my current code: [paste]. The expected behavior is: [describe]. Fix only the broken part, don't rewrite anything else."*

---

### Pattern E — "Lock the context when switching tasks"
When you finish one agent and move to the next:  
*"The SentimentAgent is done and tested. Save the final version in your context. Now let's move to the MemoryAgent. Don't touch SentimentAgent anymore."*

---

## 👥 Role-Specific Starting Prompts

---

### 🤖 Dev A — Orchestrator + Echo Agent

**First task prompt (after master opening prompt):**
```
Start with the MessageEnvelope Pydantic model and the FSMState enum.
These are the foundation that everything else depends on.

From the architecture doc Section 1.1, the MessageEnvelope has these fields:
message_id (UUID), timestamp (datetime), source_agent (str), 
target_agent (str), player_id (UUID), session_id (UUID), 
payload_type (str), payload (dict), metadata (dict).

The FSMState enum must have exactly these states:
REGISTRATION, ONBOARDING, CASUAL_CHAT, COMFORT_LIGHT, 
COMFORT_DEEP, CRISIS, STABILIZING, REFERRAL_OFFERED, REFERRAL_ACCEPTED

Build these two things only. Nothing else yet.
```

**Integration checkpoint (share with team after Hour 2):**  
→ Share `models.py` (MessageEnvelope + FSMState) with all members so everyone uses the same types.

---

### 🤖 Dev B — Sentiment + Therapy + Memory + Map Agent

**First task prompt (after master opening prompt):**
```
Start with the SentimentAgent class only.

Requirements:
- Async class with method: async def analyze(self, text: str) -> EmotionAnalysis
- EmotionAnalysis fields (from architecture Section 1.2): plutchik_scores (dict 
  with 8 emotions, each float 0-1), dominant_emotion (str), intensity (float 0-1),
  is_red_flag (bool), cognitive_distortion (str or None)
- Use FAST_MODEL (from env var) — this must be fast, under 0.5s target
- The prompt must ask for JSON output with these exact field names
- is_red_flag = True if the text contains any of: 
  "muốn tự làm đau", "không muốn sống", "chết đi", "cắt tay"
  (use regex pre-check before LLM for speed)

Build SentimentAgent only. Test with input: "tui thi rớt rồi, tui là kẻ vô dụng"
Expected: dominant_emotion=sadness, cognitive_distortion=labeling, is_red_flag=False
```

---

### 🗄️ Dev C — Database + FastAPI

**First task prompt (after master opening prompt):**
```
Start with the database migration script only.

From architecture Section 8, create SQL CREATE TABLE statements for:
1. player_profiles (all columns from Table 1 in Section 8.2)
2. daily_memories
3. emotion_analyses  
4. therapy_sessions
5. referral_history
6. state_snapshots

Use PostgreSQL syntax. Add IF NOT EXISTS to all tables.
Add indexes on player_id foreign keys for query performance.

After the SQL, create a database.py file with:
- asyncpg connection pool setup
- get_db() dependency for FastAPI
- One test query: SELECT 1 to verify connection

Do not create any API routes yet. Database first.
```

**Critical: share with team after Hour 2:**  
→ Paste your final table schemas into the team chat so Dev A/B know exact column names when calling Memory Agent.

---

### 🎮 Dev D — Unity

**Unity is not vibe-coded with Python — but same principle applies.**

**First task (before any Unity scripting):**
```
Create ApiClient.cs — a reusable HTTP client class that:
1. Has a base URL field (set to localhost:8000 for now)
2. Has a method: PostChat(string playerId, string sessionId, string text)
   - Calls POST /chat
   - Returns a ChatResponse object with fields: agent_response (string), 
     map_command (MapCommand object or null)
3. Has a method: PostSignup(string gmail, string password, string username)
4. Has a method: PostSignin(string gmail, string password)
5. Uses UnityWebRequest (not HttpClient) for Unity compatibility
6. All methods are async (use async/await with UniTask or Coroutine)

Show me ApiClient.cs only. We will test it after Dev C has the endpoint running.
```

**Before building UI screens:** Confirm with Dev C what the exact JSON response format is. Don't assume — ask for the Postman screenshot or curl output.

---

## 🔗 Step 5 — Integration Rules (Read Every Hour)

The most dangerous moment in a hackathon is when **two people's code meets for the first time and breaks**. Prevent this:

| When | Who | Action |
|---|---|---|
| Hour 2 | Dev A | Share `models.py` in team chat — everyone imports from here |
| Hour 3 | Dev C | Share `POST /chat` curl example with real response JSON |
| Hour 4 | Dev B | Share `SentimentAgent` test output — Dev A copies the expected format |
| Hour 6 | Dev A | Run end-to-end: one real message through the full pipeline |
| Hour 8 | Dev D | Unity sends real request to Dev C's running server |

**The 30-minute rule:** If you are stuck for 30 minutes → stop, paste your code + error in the team chat → ask for help. Don't silent-suffer.

---

## ⚠️ What to do when the AI goes wrong

| Symptom | What happened | Fix |
|---|---|---|
| AI writes code that doesn't match the architecture doc | It forgot context | Re-paste the relevant section of the architecture doc |
| AI adds features you didn't ask for | Prompt was too vague | Restart with Pattern A — one specific thing at a time |
| AI keeps making the same mistake | Bad context is stuck | Start a new chat with the master opening prompt |
| AI-generated code works in isolation but breaks in integration | Interface mismatch | Compare Pydantic model field names against `models.py` from Dev A |
| You don't understand what the AI wrote | Ask before using it | Prompt: *"Explain this code line by line. I need to understand it before we continue."* |

---

## ✅ End of Day 1 Checklist — For the Leader

Before calling it a night, verify each member has:

- [ ] Dev A: Orchestrator handles `CASUAL_CHAT` → `COMFORT_DEEP` transition. Echo Agent generates a response. Verifier rules are in the system prompt.
- [ ] Dev B: SentimentAgent correctly identifies `is_red_flag=True` on crisis messages. MemoryAgent writes and reads from DB.
- [ ] Dev C: `POST /chat` returns `{ agent_response, map_command }`. Auth endpoints work.
- [ ] Dev D: Unity sends a message to `POST /chat` and displays the response text in the chat bubble.

If all 4 are true → you have a demo. Everything else is polish.

---

> 🎯 **Leader's reminder:** The goal of vibe coding is to move fast without breaking things.  
> Give the AI **one clear task**, **review the output**, **test it immediately**, then move on.  
> Quality control is YOUR job. Speed is the AI's job.
