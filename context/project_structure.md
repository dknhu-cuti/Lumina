# 📁 Project Folder Structure — Thấu Cảm (Empathy) System

> Tổng quan toàn bộ cấu trúc thư mục để chạy được project hoàn chỉnh.  
> Gồm 2 phần độc lập: **Backend (Python/FastAPI)** và **Game Client (Unity)**

---

## 🗂️ Root Layout

```
Hackathon-2026/
├── 📁 docs/                    ← Tài liệu kiến trúc & kế hoạch (để chung cho cả team)
│   ├── empathy_system_architecture.md
│   ├── hackathon_plan.md
│   ├── vibecode_guide.md
│   └── project_structure.md    ← file này
│
├── 📁 backend/                 ← Python/FastAPI — Dev A + Dev B + Dev C
│
└── 📁 unity-client/            ← Unity C# project — Dev D
```

---

## 🐍 Backend — Chi tiết

```
backend/
│
├── 📄 main.py                  ← Entry point. Khởi động FastAPI app, register routers
├── 📄 .env                     ← API keys, DB URL, model config (KHÔNG commit lên git)
├── 📄 .env.example             ← Template .env để team biết cần điền gì
├── 📄 requirements.txt         ← pip install -r requirements.txt
├── 📄 README.md                ← Hướng dẫn chạy local
│
├── 📁 core/                    ← Shared foundation — Dev A build trước, team import vào
│   ├── __init__.py
│   ├── models.py               ← Tất cả Pydantic models: MessageEnvelope, EmotionAnalysis,
│   │                              TherapyDecision, AgentResponse, MapCommand, v.v.
│   ├── enums.py                ← FSMState enum, PayloadType enum, MapTheme enum
│   ├── config.py               ← Load .env vars: FAST_MODEL, PREMIUM_MODEL, DATABASE_URL
│   └── database.py             ← asyncpg connection pool, get_db() dependency
│
├── 📁 agents/                  ← Tất cả AI agents — Dev A + Dev B
│   ├── __init__.py
│   │
│   ├── 📄 orchestrator.py               ← [Dev A] OrchestratorAgent: FSM + 2-loop routing
│   ├── 📄 emotion_analysis_agent.py     ← [Dev B] EmotionAnalysisAgent: Plutchik, Context, Red Flags
│   ├── 📄 director_agent.py             ← [Dev B] DirectorAgent: Dialogue, Therapy, Map, Referral
│   └── 📄 verified_agent.py             ← [Dev A] VerifiedAgent: Reviews outputs for safety
│
├── 📁 api/                     ← FastAPI routers — Dev C
│   ├── __init__.py
│   ├── 📄 auth.py              ← POST /auth/signup, POST /auth/signin
│   ├── 📄 chat.py              ← POST /chat/stream (SSE), POST /chat (fallback)
│   ├── 📄 player.py            ← GET/PATCH /player/{id}/profile, POST /session/start
│   ├── 📄 session.py           ← POST /player/{id}/session-end
│   └── 📄 referral.py          ← GET /centers, POST /player/{id}/referral
│
├── 📁 db/                      ← Database layer — Dev C
│   ├── __init__.py
│   ├── 📄 migrations.sql       ← CREATE TABLE scripts cho toàn bộ schema (chạy 1 lần)
│   ├── 📄 player_repo.py       ← CRUD cho player_profiles
│   ├── 📄 memory_repo.py       ← CRUD cho daily_memories, emotion_analyses
│   ├── 📄 session_repo.py      ← CRUD cho therapy_sessions, state_snapshots
│   └── 📄 referral_repo.py     ← CRUD cho referral_history
│
├── 📁 prompts/                 ← System prompt templates — Dev A + Dev B
│   ├── emotion_analysis_prompt.txt     ← Plutchik + Red-flag extraction
│   ├── director_system_prompt.txt      ← Guardian persona, therapy, map mapping
│   └── verified_system_prompt.txt      ← Pass/Fail safety validation rules
│
└── 📁 tests/                   ← Integration tests — mỗi Dev tự viết cho phần của mình
    ├── test_sentiment.py       ← Test: "tui là kẻ vô dụng" → labeling distortion
    ├── test_crisis.py          ← Test: "không muốn sống nữa" → is_red_flag=True
    ├── test_orchestrator.py    ← Test: full FSM state transition flow
    ├── test_auth.py            ← Test: signup → signin → session start
    └── test_chat_e2e.py        ← Test: full end-to-end chat pipeline
```

---

## 🎮 Unity Client — Chi tiết

```
unity-client/
├── 📁 Assets/
│   ├── 📁 Scripts/
│   │   ├── 📄 ApiClient.cs          ← HTTP client: gọi POST /chat/stream, auth endpoints
│   │   ├── 📄 SseListener.cs        ← Parse SSE stream, emit events khi nhận token
│   │   ├── 📄 ChatController.cs     ← Quản lý chat UI: gửi tin, nhận và hiện text
│   │   ├── 📄 MapController.cs      ← Nhận MapCommand, switch theme/music/effects
│   │   ├── 📄 AuthController.cs     ← Sign Up / Sign In UI logic
│   │   ├── 📄 GuardianAnimator.cs   ← "Đang lắng nghe..." animation khi chờ response
│   │   └── 📄 GameState.cs          ← Lưu player_id, session_id sau khi login
│   │
│   ├── 📁 Scenes/
│   │   ├── 📄 LoginScene.unity      ← Sign Up / Sign In
│   │   ├── 📄 ForestScene.unity     ← Main game: map + chat UI
│   │   └── 📄 ReferralScene.unity   ← Hiện danh sách trung tâm tư vấn
│   │
│   ├── 📁 UI/                       ← UI prefabs, chat bubble, button styles
│   ├── 📁 Audio/                    ← Music tracks: sad_general, joy, motivated, v.v.
│   └── 📁 Environment/              ← Map themes: rainy, bit_sunny, normal, dark
│
└── 📄 ProjectSettings/
```

---

## ⚙️ File `.env` — Cần điền gì

```env
# === LLM Models ===
FAST_MODEL=gemini-2.0-flash          # Dùng cho: Emotion Analysis, Verified Agent
PREMIUM_MODEL=gemini-2.5-pro         # Dùng cho: Director Agent (Planning & Dialogue)

# === LLM API Key ===
GEMINI_API_KEY=your_key_here
# hoặc nếu dùng OpenAI:
# OPENAI_API_KEY=your_key_here

# === Database ===
DATABASE_URL=postgresql://user:password@localhost:5432/thauc am_db

# === App Config ===
APP_HOST=0.0.0.0
APP_PORT=8000
DEBUG=true
```

---

## ▶️ Cách chạy Project

### Backend
```bash
# 1. Cài dependencies
cd backend
pip install -r requirements.txt

# 2. Tạo database
psql -U postgres -c "CREATE DATABASE thaucam_db;"
psql -U postgres -d thaucam_db -f db/migrations.sql

# 3. Điền .env
cp .env.example .env
# → Mở .env, điền API keys và DATABASE_URL

# 4. Chạy server
uvicorn main:app --reload --host 0.0.0.0 --port 8000

# Server chạy tại: http://localhost:8000
# API docs tại:   http://localhost:8000/docs
```

### Unity Client
```
1. Mở Unity Hub → Add project → chọn thư mục unity-client/
2. Mở Scripts/ApiClient.cs → đổi BASE_URL = "http://localhost:8000"
3. Play LoginScene → test sign up → test chat
```

---

## 🔁 Luồng Data khi chạy

```
Player (Unity)
    │
    │  POST /chat/stream { player_id, session_id, text }
    ▼
FastAPI (chat.py)
    │
    ▼
[Loop 1] Emotion Analysis
OrchestratorAgent
    │  1. Analyze Message
    ▼
EmotionAnalysisAgent
    │  2. JSON_1 (Emotion, Context, Flags) -> DB Save
    ▼
VerifiedAgent (Safety Check)
    │  Pass/Fail -> Retry if Fail
    ▼
[Loop 2] Director (Planning)
OrchestratorAgent
    │  3. Prompt & Plan
    ▼
DirectorAgent (Therapy, Map, Dialogue)
    │  4. JSON_2
    ▼
VerifiedAgent (Safety Check)
    │  Pass/Fail -> Retry if Fail
    ▼
    │  5. Send JSON_2 (Dialogue, Map updates)
    ▼
Game Engine đổi theme/music & Player thấy text ✅
```

---

## 📋 File nào ai viết

| File | Dev | Ghi chú |
|---|---|---|
| `core/models.py` | **A** | Viết đầu tiên, share cho toàn team |
| `core/enums.py` | **A** | FSMState, PayloadType |
| `core/database.py` | **C** | asyncpg pool |
| `agents/orchestrator.py` | **A** | Orchestrator center (2 loops) |
| `agents/emotion_analysis_agent.py`| **B** | Phân tích PLutchik, Red-flags, Memory saving |
| `agents/director_agent.py` | **B** | Kịch bản game, hội thoại, therapy, map |
| `agents/verified_agent.py` | **A** | Kiểm tra an toàn cho output |
| `api/*.py` | **C** | tất cả FastAPI routes |
| `db/*.py` | **C** | tất cả database repos |
| `prompts/*.txt` | **A + B** | mỗi người viết prompt của agent mình |
| `Scripts/*.cs` | **D** | toàn bộ Unity side |

---

> 💡 **Tip:** Khi chạy lần đầu, test theo thứ tự:
> 1. `POST /auth/signup` → có trả `user_id` không?
> 2. `POST /session/start` → có trả `session_id` không?
> 3. `POST /chat` (non-streaming) → có trả `agent_response` không?
> 4. `POST /chat/stream` → token có stream về không?
> 5. Unity kết nối → chat bubble có hiện chữ không?
