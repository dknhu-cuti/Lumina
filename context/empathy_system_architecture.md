# 🧠 Empathy System — Multi-Agent ReAct Architecture

> **Feature:** Thấu Cảm (Empathy) — Healing Forest Game  
> **Architecture Pattern:** ReAct (Reason + Act) for Multi-Agent Systems  
> **Version:** 1.0  
> **Date:** 2026-04-14

---

## Table of Contents

1. [Data Type Conventions](#1-data-type-conventions)
2. [High-Level System Architecture](#2-high-level-system-architecture)
    - [2.3 Memory Architecture](#23-memory-architecture)
3. [Feature 1 — Companion Chat & Bonding](#3-feature-1--companion-chat--bonding)
4. [Feature 2 — Emotional Comfort & Therapeutic Guidance](#4-feature-2--emotional-comfort--therapeutic-guidance)
5. [Feature 3 — Living Map (Dynamic Environment)](#5-feature-3--living-map-dynamic-environment)
6. [Feature 4 — Crisis Hotline & Professional Referral](#6-feature-4--crisis-hotline--professional-referral)
7. [Agent Summary Table](#7-agent-summary-table)
8. [Database Schema](#8-database-schema)
9. [State Management Mechanism](#9-state-management-mechanism)
10. [Optimization & Latency Mitigation](#10-optimization--latency-mitigation)

---

## 1. Data Type Conventions

> All inter-agent communication follows a **unified message envelope** to ensure consistency across the system.

### 1.1 Standard Message Envelope

```json
{
  "message_id": "uuid-v4",
  "timestamp": "ISO-8601",
  "source_agent": "agent_name",
  "target_agent": "agent_name",
  "player_id": "uuid-v4",
  "session_id": "uuid-v4",
  "payload_type": "<see below>",
  "payload": { },
  "metadata": {
    "react_step": "Thought | Action | Observation",
    "state_id": "fsm_state_name",
    "retry_count": 0
  }
}
```

### 1.2 Payload Types Reference

| Payload Type | Format | Description | Example |
|---|---|---|---|
| `PlayerMessage` | `{ "text": string, "input_mode": "text"\|"voice" }` | Raw player input | `{ "text": "Tui buồn quá", "input_mode": "text" }` |
| `EmotionAnalysis` | `{ "plutchik_scores": {joy,trust,fear,surprise,sadness,disgust,anger,anticipation: float[0-1]}, "dominant_emotion": string, "intensity": float[0-1], "is_red_flag": bool, "cognitive_distortion": string\|null }` | Emotion analysis result | `{ "plutchik_scores": {...}, "dominant_emotion": "sadness", "intensity": 0.78, "is_red_flag": false, "cognitive_distortion": "labeling" }` |
| `TherapyDecision` | `{ "method": "CBT"\|"ACT"\|"CASUAL_COMFORT"\|null, "rationale": string, "evidence_refs": string[] }` | Selected therapeutic approach | `{ "method": "CBT", "rationale": "cognitive distortion detected: labeling", "evidence_refs": ["mem_0023"] }` |
| `AgentResponse` | `{ "text": string, "tone": string, "intent": string }` | Agent's conversational reply | `{ "text": "Tui hiểu mà...", "tone": "empathetic", "intent": "validate_emotion" }` |
| `MapCommand` | `{ "map_theme": "rainy"\|"bit_sunny"\|"normal"\|"dark", "music_track": "sad_that_tinh"\|"sad_general"\|"joy"\|"normal"\|"motivated", "effects": string[] }` | Map environment change command | `{ "map_theme": "rainy", "music_track": "sad_general", "effects": ["light_rain","fog"] }` |
| `ProfileUpdate` | `{ "field": string, "value": any, "confidence": float[0-1], "source": "explicit"\|"inferred" }` | Player profile data extraction | `{ "field": "hobby", "value": "vẽ tranh", "confidence": 0.92, "source": "inferred" }` |
| `HotlineReferral` | `{ "trigger_reason": string, "stabilized": bool, "suggested_centers": CenterInfo[] }` | Crisis referral payload | `{ "trigger_reason": "self-harm ideation", "stabilized": true, "suggested_centers": [...] }` |
| `VerificationResult` | `{ "is_approved": bool, "feedback": string }` | Safety check result | `{ "is_approved": false, "feedback": "too judgmental" }` |
| `MemorySummary` | `{ "date": "YYYY-MM-DD", "summary_text": string, "topics": string[], "emotion_snapshot": EmotionAnalysis }` | Daily memory digest | `{ "date": "2026-04-14", "summary_text": "...", "topics": ["exam","family"], ... }` |
| `StateTransition` | `{ "from_state": string, "to_state": string, "trigger": string, "context": object }` | FSM state change event | `{ "from_state": "CASUAL_CHAT", "to_state": "COMFORT_LIGHT", "trigger": "sadness_detected" }` |

---

## 2. High-Level System Architecture

### 2.1 Agent Roster

| Agent | Role |
|---|---|
| **Orchestrator** | Central router & controller. Manages 2-loop flow: calls Emotion Analysis, verifies, then calls Director, verifies, and finalizes output to Unity Game. |
| **Emotion Analysis Agent** | Analyzes player using Plutchik (9 metrics), analyzes context & saves memories, detects negative distortions & red flags. |
| **Director Agent** (Planning) | Receives verified emotion analysis (JSON_1) to govern the game loop: generates conversational dialogue/therapeutic prompts, handles referral suggestions, and updates map weather/music. |
| **Verified Agent** | Reviews outputs from other agents (Emotion Analysis and Director) ensuring safety, accuracy, and therapeutic compliance (Pass/Fail). |

### 2.2 System-Level Orchestration Diagram

```mermaid
graph TB
    subgraph "Player Interface"
        P["🎮 Player"]
        GE["🕹️ Unity Game<br/>(Dialogue, Map, Music, Effects)"]
    end

    subgraph "Core Agents"
        OA["⚙️ Orchestrator (Trung tâm)"]
        EA["🧠 Emotion Analysis Agent"]
        VA["🛡️ Verified Agent"]
        DA["🎬 Director Agent (Planning)"]
    end

    subgraph "Data Layer"
        DB[("Database<br/>(Player Profile, Memories)")]
    end

    %% Player Message In
    P -- "PlayerMessage<br/>(text/voice)" --> OA

    %% [Loop 1] Emotion Analysis
    OA -- "1. Analyze Message" --> EA
    EA -- "Save Context" --> DB
    EA -- "JSON_1 (Emotion, Context, Red Flags)" --> OA
    OA -- "2. Check JSON_1" --> VA
    VA -- "Pass/Fail" --> OA
    OA -. "If Fail: Feedback/Retry" .-> EA

    %% [Loop 2] Director (Planning)
    OA -- "3. Prompt & Plan<br/>(with JSON_1)" --> DA
    DA -- "JSON_2 (Dialogue, Map, Music)" --> OA
    OA -- "4. Check JSON_2" --> VA
    VA -- "Pass/Fail" --> OA
    OA -. "If Fail: Feedback/Retry" .-> DA

    %% Output Output
    OA -- "5. Send JSON_2" --> GE
    GE -- "Updates UI & Environment" --> P

    %% Styling
    style P fill:#a8e6cf,stroke:#333,color:#000
    style OA fill:#ffd3b6,stroke:#d35400,color:#000
    style EA fill:#ffaaa5,stroke:#c0392b,color:#000
    style VA fill:#bdc3c7,stroke:#7f8c8d,color:#000
    style DA fill:#ffeaa7,stroke:#f39c12,color:#000
    style DB fill:#dfe6e9,stroke:#636e72,color:#000
    style GE fill:#dcedc1,stroke:#27ae60,color:#000
```

---

### 2.3 Memory Architecture

To ensure the system personalizes the game to each player and maintains highly contextual interactions over time, the system implements three distinct layers of memory:

1. **Short-Term Memory (Session Context)**
   - **Purpose:** Maintains the immediate context of the ongoing conversation session so agents don't "forget" what was said two seconds ago.
   - **Mechanism:** The **Orchestrator** stores the recent chat history (e.g., the last N interactions) in the active session's memory buffer. It attaches this array into `JSON_1` and passes it to the instances, enabling the agents to resolve conversational references natively.

2. **Persistent Memory (Player Profile)**
   - **Purpose:** Tracks demographic and foundational information to deeply *"personalize new chats"* and retain identity across sessions (*"survive new chat"*).
   - **Mechanism:** Stored in the `player_profiles` database table. It collects basic parameters (pronouns, age, gender) during Onboarding, and continuously extracts implicit traits during casual chat (hobbies, education, dislikes). This ensures the Director Agent always generates responses tailored uniquely to the player.

3. **Long-Term Memory (Archival & Semantic Retrieval)**
   - **Purpose:** Archives therapy histories, daily conversation outcomes, and analysis results to build long-term therapeutic empathy.
   - **Mechanism:** Stored via `daily_memories` and `emotion_analyses` (utilizing a Vector/Semantic Search approach). When a player faces a cognitive distortion, the Emotion Analysis Agent retrieves past evidence (e.g., "But you won a painting contest last month!") by *meaning or vector search* to assist the Director Agent in formulating CBT challenges.

---

## 3. Feature 1 — Companion Chat & Bonding

### 3.1 Overview

The Guardian (Director Agent) acts as a persistent companion who walks alongside the player in the Healing Forest. It engages in casual conversation, collects profile information organically, and builds rapport over time.

### 3.2 Sub-flows

#### 3.2.1 Account Registration / Login & Onboarding

| Step | Actor | Action | Input | Output |
|---|---|---|---|---|
| 1a (Sign up) | Player | Submits registration form | `{ gmail, password, username }` — from UI form | → `PlayerProfile` created in DB, returns `user_id` (registration order number) |
| 1b (Sign in) | Player | Submits login form | `{ gmail, password }` — from UI form | → Retrieves `PlayerProfile` from DB, skips to step 6 if onboarding already complete |
| 2 | Orchestrator | Triggers onboarding questionnaire | `StateTransition { to_state: "ONBOARDING" }` | → Director Agent receives onboarding prompt |
| 3 | Director Agent | Asks onboarding questions one-by-one | Onboarding template (gender, age, pronoun, self-description) | → `AgentResponse` to Player |
| 4 | Player | Answers each question | `PlayerMessage` — from chat input | → forwarded to Orchestrator |
| 5 | Orchestrator | Routes to Emotion Analysis Agent | `ProfileUpdate { field, value, source: "explicit" }` | → saved to `player_profiles` table |
| 6 | Orchestrator | Checks info completeness against **Target Info Checklist** | Checklist diff vs. current profile | → `StateTransition { to_state: "CASUAL_CHAT" }` when complete |

**Target Info Checklist (User Profile):**

| Nhóm Dữ Liệu | Trường Dữ Liệu (Field) | Chức Năng / Mục Đích (Ví dụ) |
|---|---|---|
| **1. Identity**<br/>*(Bề nổi: Định danh & Giao tiếp)* | `nickname`<br/>`preferred_pronoun`<br/>`bio_context` | Tên người chơi muốn gọi.<br/>Đại từ xưng hô (Cậu, anh...).<br/>Hoàn cảnh hiện tại (VD: Đang thực tập). |
| **2. Psychological**<br/>*(Tâm lý cốt lõi)* | `personality_traits`<br/>`core_motivations`<br/>`frustrations_triggers`<br/>`coping_mechanisms` | Nét tính cách (Độc lập, cầu toàn...).<br/>Động lực sống (Sự an toàn...).<br/>Sự việc gây trigger/khó chịu.<br/>Cách đối phó nỗi đau (Trốn tránh...). |
| **3. Implicit Traits**<br/>*(Đặc điểm đời sống)* | `occupation_education`<br/>`hobbies_interests`<br/>`dislikes`<br/>`major_life_events` | Nghề nghiệp/Ngành học.<br/>Sở thích (Để AI rủ rê).<br/>Sự vật/việc bị ghét (Để AI né tránh).<br/>Sự kiện lớn (Làm evidence CBT). |
| **4. Therapeutic State**<br/>*(Trạng thái trị liệu)* | `healing_goal`<br/>`frequent_cognitive_distortions`<br/>`bonding_level`<br/>`last_session_summary` | Mục tiêu tham gia game.<br/>Lỗi tư duy (Hay vơ đũa cả nắm...).<br/>Độ thân thiện (Mở khóa thoại).<br/>Tóm tắt phiên chat trước. |

#### 3.2.2 Casual Conversation Loop (ReAct Cycle)

```mermaid
sequenceDiagram
    participant P as 🎮 Player
    participant EA as 🗣️ Director Agent
    participant OA as 🎯 Orchestrator
    participant SA as 🔬 Emotion Analysis Agent
    participant MA as 🧠 Emotion Analysis Agent

    P->>EA: PlayerMessage { text, input_mode }
    EA->>OA: Forward PlayerMessage + conversation_history

    Note over OA: 💭 THOUGHT: New player message received.<br/>Need emotion analysis + memory context.

    OA->>SA: PlayerMessage (analyze emotion)
    SA-->>OA: EmotionAnalysis { plutchik_scores, dominant_emotion,<br/>intensity, is_red_flag, cognitive_distortion }

    Note over OA: 💭 THOUGHT: Emotion is neutral/positive.<br/>No red flag. Stay in CASUAL_CHAT state.<br/>Check if we can collect missing profile info.

    OA->>MA: Query: missing profile fields + recent context
    MA-->>OA: { missing_fields: ["occupation"],<br/>recent_topics: ["school", "music"],<br/>evidence: [] }

    Note over OA: 🎬 ACTION: Compose casual reply.<br/>Subtly ask about occupation since<br/>'school' topic is a natural bridge.

    OA->>EA: { AgentResponse prompt,<br/>instruction: "reply casually,<br/>weave in question about occupation",<br/>tone: "friendly" }

    EA->>P: AgentResponse { text: "Ê nghe bạn nói về<br/>trường hoài á, bạn đang học hay<br/>đi làm rồi nè?", tone: "casual" }

    P->>EA: PlayerMessage { text: "Tui đang học năm 3 CNTT nè" }
    EA->>OA: Forward PlayerMessage

    Note over OA: 🔍 OBSERVATION: Player revealed education info.<br/>Extract and store.

    OA->>MA: ProfileUpdate { field: "education_status",<br/>value: "3rd year CS student",<br/>confidence: 0.95, source: "inferred" }
    MA-->>OA: Stored successfully

    OA->>EA: { instruction: "acknowledge naturally, continue conversation" }
    EA->>P: AgentResponse { text: "Ồ CNTT năm 3 ngon lành!<br/>Vậy bạn thích mảng nào nhất?" }
```

### 3.3 Detailed I/O Specification

| Direction | From → To | Payload Type | Content | Purpose |
|---|---|---|---|---|
| → | Player → Orchestrator | `AuthRequest` (Sign Up) | `{ gmail, password, username }` | Register new account |
| ← | Orchestrator → Player | `AuthResponse` | `{ success: bool, user_id: int }` | Returns `user_id` (registration order number in DB) on sign up |
| → | Player → Orchestrator | `AuthRequest` (Sign In) | `{ gmail, password }` | Login to existing account, retrieve DB profile |
| → | Player → Director Agent | `PlayerMessage` | Raw text or voice transcript | Player's conversational input |
| → | Director Agent → Orchestrator | `PlayerMessage` + `conversation_history[]` | Message with context window | Provide full context for routing |
| → | Orchestrator → Emotion Analysis Agent | `PlayerMessage` | Text to analyze | Emotion classification |
| ← | Emotion Analysis Agent → Orchestrator | `EmotionAnalysis` | Plutchik scores + flags | Emotion state for routing decisions |
| → | Orchestrator → Emotion Analysis Agent | `Query { type, filters }` | Profile completeness check or context retrieval | Fetch missing fields, recent topics |
| ← | Emotion Analysis Agent → Orchestrator | `{ missing_fields, recent_topics, evidence }` | Profile gaps + conversation context | Inform conversation strategy |
| → | Orchestrator → Director Agent | `{ prompt, instruction, tone }` | Guided prompt for LLM generation | Control Director Agent's response behavior |
| ← | Director Agent → Player | `AgentResponse` | Final dialogue text | What the player sees/hears |
| → | Orchestrator → Emotion Analysis Agent | `ProfileUpdate` | Extracted profile field + value | Persistent profile building |

---

## 4. Feature 2 — Emotional Comfort & Therapeutic Guidance

### 4.1 Overview

When the Emotion Analysis Agent detects negative emotions, the system transitions from casual chat to a therapeutic mode. Two comfort levels exist:

- **Light Comfort** — for mild sadness/frustration (intensity < 0.6)
- **Deep Therapy** — for escalated negativity (intensity ≥ 0.6), using CBT and/or ACT methods

### 4.2 Therapy Method Selection Logic

```mermaid
graph TD
    START["EmotionAnalysis received<br/>intensity >= COMFORT_THRESHOLD"] --> CHECK_DISTORTION{"Cognitive distortion<br/>detected?"}

    CHECK_DISTORTION -- "Yes: labeling, overgeneralization,<br/>catastrophizing, etc." --> CBT_PATH["🧩 CBT Path<br/>Challenge the distorted thought<br/>with evidence from memory"]

    CHECK_DISTORTION -- "No distortion but<br/>unchangeable reality or<br/>natural grief" --> ACT_PATH["🌊 ACT Path<br/>Accept the emotion without judgment,<br/>defuse from thought attachment"]

    CHECK_DISTORTION -- "Unclear /<br/>mixed signals" --> PROBE["🔍 Probing Phase<br/>Ask open-ended questions<br/>to clarify the situation"]

    PROBE --> CHECK_DISTORTION

    CBT_PATH --> EVIDENCE_CHECK{"Emotion Analysis Agent has<br/>counter-evidence?"}
    EVIDENCE_CHECK -- "Yes" --> CBT_CHALLENGE["Present evidence to<br/>challenge distorted belief"]
    EVIDENCE_CHECK -- "No" --> CBT_QUESTION["Ask guided questions<br/>to surface positive experiences"]
    CBT_CHALLENGE --> PROGRESS_CHECK
    CBT_QUESTION --> PROGRESS_CHECK

    ACT_PATH --> ACT_VALIDATE["Validate emotion<br/>no rebuttal"]
    ACT_VALIDATE --> ACT_DEFUSE["Defuse: separate self<br/>from the thought"]
    ACT_DEFUSE --> PROGRESS_CHECK

    PROGRESS_CHECK{"Player shows<br/>improved mood?<br/>confirm with player"} -- "Yes: ask confirmation" --> CONFIRM["Ask: feeling better now?"]
    CONFIRM -- "Player confirms" --> RESOLVED["Transition to CASUAL_CHAT"]
    CONFIRM -- "Not yet" --> CHECK_DISTORTION
    PROGRESS_CHECK -- "No / escalating" --> RECHECK_FLAG{"Red flag<br/>detected?"}
    RECHECK_FLAG -- "Yes" --> CRISIS["Feature 4: Crisis Hotline"]
    RECHECK_FLAG -- "No" --> CHECK_DISTORTION

    style CBT_PATH fill:#ffeaa7,stroke:#f39c12,color:#000
    style ACT_PATH fill:#81ecec,stroke:#00cec9,color:#000
    style CRISIS fill:#ff7675,stroke:#d63031,color:#fff
    style RESOLVED fill:#55efc4,stroke:#00b894,color:#000
```

### 4.3 Therapeutic Conversation Flow (ReAct Cycle)

```mermaid
sequenceDiagram
    participant P as 🎮 Player
    participant EA as 🗣️ Director Agent
    participant OA as 🎯 Orchestrator
    participant SA as 🔬 Emotion Analysis Agent
    participant MA as 🧠 Emotion Analysis Agent
    participant TA as 💊 Director Agent

    P->>EA: PlayerMessage: "Tui thi rớt rồi, tui là kẻ vô dụng"
    EA->>OA: Forward PlayerMessage

    Note over OA: 💭 THOUGHT: Analyze emotion first.

    OA->>SA: PlayerMessage (analyze)
    SA-->>OA: EmotionAnalysis:<br/>dominant=sadness, intensity=0.78,<br/>is_red_flag=false,<br/>cognitive_distortion=labeling

    Note over OA: 💭 THOUGHT: Intensity 0.78 >= 0.6 threshold.<br/>Cognitive distortion labeling detected.<br/>Transition to DEEP_THERAPY state.<br/>Need CBT approach + evidence from memory.

    OA->>OA: StateTransition: CASUAL_CHAT to DEEP_THERAPY

    OA->>MA: Query: type=counter_evidence,<br/>distortion=labeling,<br/>topic=self-worth/achievement
    MA-->>OA: evidence:<br/>2026-03-20 Player won painting contest<br/>2026-04-01 Player helped friend debug project

    OA->>TA: EmotionAnalysis + evidence_list + player_context
    TA-->>OA: TherapyDecision:<br/>method=CBT,<br/>rationale=labeling distortion with counter-evidence,<br/>guided_prompt=Acknowledge pain first then<br/>present evidence of past achievements

    Note over OA: 🎬 ACTION: Send therapy-guided prompt<br/>to Director Agent for response generation.

    OA->>EA: TherapyDecision + evidence +<br/>instruction: empathetic tone, validate first,<br/>then introduce counter-evidence naturally

    EA->>P: AgentResponse:<br/>"Thi rớt thì buồn thiệt, tui hiểu mà...<br/>Nhưng nè, bạn còn nhớ hồi tháng 3<br/>bạn thắng cuộc thi vẽ không?<br/>Hay hôm bạn giúp bạn mình debug<br/>xong project - lúc đó bạn giỏi lắm mà.<br/>Vô dụng thì hơi oan cho bạn rồi nha"

    P->>EA: PlayerMessage: "Ừ ha... nhưng mà lần này tui cố gắng nhiều lắm..."
    EA->>OA: Forward

    OA->>SA: Analyze
    SA-->>OA: EmotionAnalysis: sadness=0.55, intensity decreased

    Note over OA: 🔍 OBSERVATION: Intensity dropping 0.78 to 0.55.<br/>Player acknowledged evidence.<br/>Continue CBT. Probe further.

    OA->>EA: instruction: Validate effort, ask about what they learned
    EA->>P: AgentResponse: "Cố gắng nhiều mà chưa đạt<br/>thì đau thiệt. Nhưng cố gắng đó<br/>không mất đi đâu - bạn học được gì<br/>từ lần này không?"

    Note over OA: ... cycle continues until<br/>player shows positive shift

    P->>EA: PlayerMessage: "Ừ chắc tui cũng rút được kinh nghiệm..."
    EA->>OA: Forward
    OA->>SA: Analyze
    SA-->>OA: EmotionAnalysis: sadness=0.3, anticipation=0.4

    Note over OA: 💭 THOUGHT: Mood improved significantly.<br/>Confirm with player before closing therapy.

    OA->>EA: instruction: Ask confirmation, is player feeling better?
    EA->>P: "Nghe bạn nói vậy tui vui ghê.<br/>Bạn cảm thấy ổn hơn chưa?"
    P->>EA: "Ừ ổn hơn rồi, cảm ơn nha"

    OA->>OA: StateTransition: DEEP_THERAPY to CASUAL_CHAT
    OA->>MA: Store therapy session: duration, method=CBT, outcome=resolved
```

### 4.4 Detailed I/O Specification

| Direction | From → To | Payload Type | Content | Purpose |
|---|---|---|---|---|
| → | Orchestrator → Emotion Analysis Agent | `PlayerMessage` | Current player text | Emotion re-evaluation per turn |
| ← | Emotion Analysis Agent → Orchestrator | `EmotionAnalysis` | Scores + distortion type | Determine therapy method |
| → | Orchestrator → Emotion Analysis Agent | `Query { type: "counter_evidence" }` | Distortion type + relevant topics | Retrieve past positive evidence for CBT |
| ← | Emotion Analysis Agent → Orchestrator | `{ evidence: string[] }` | List of relevant past memories | Used by Director Agent to construct challenge |
| → | Orchestrator → Director Agent | `EmotionAnalysis` + `evidence[]` + context | Full therapeutic context | Select CBT/ACT and generate guided prompt |
| ← | Director Agent → Orchestrator | `TherapyDecision` | Method + rationale + prompt template | Controls Director Agent's therapeutic behavior |
| → | Orchestrator → Director Agent | `TherapyDecision` + `evidence` + `instruction` | Complete therapy-guided prompt | Echo generates player-facing response |
| ← | Director Agent → Player | `AgentResponse` | Therapeutic dialogue | What the player reads |
| → | Orchestrator → Emotion Analysis Agent | `TherapySession { duration, method, outcome }` | Session log | Track therapy effectiveness |

---

## 5. Feature 3 — Living Map (Dynamic Environment)

### 5.1 Overview

The game environment dynamically reflects the player's emotional state — weather, lighting, music, and visual effects all change in real-time.

### 5.2 Emotion-to-Environment Mapping Table

| Emotion State | Map Theme | Music Track | Special Effects |
|---|---|---|---|
| Sadness (mild-moderate) | `rainy` | `sad_general` | Light rain, muted colors |
| Sadness (heartbreak topic) | `rainy` | `sad_that_tinh` | Rain + falling petals |
| Joy / Positive | `bit_sunny` | `joy` | Sunbeams through canopy, brighter palette |
| Stress / Anxiety | `dark` | `sad_general` | Dense fog, muted environment |
| Neutral / Calm | `normal` | `normal` | Default forest ambiance |
| Motivated / Resolved | `bit_sunny` | `motivated` | Warm light, slight breeze animation |
| Night (23:00-05:00 real time) | _(overlay)_ | _(unchanged)_ | Glowing mushrooms + fireflies |
| Post-therapy resolved | _(transition)_ | _(transition)_ | Fog clearing animation, light beam |

### 5.3 Living Map Data Flow (ReAct Cycle)

```mermaid
sequenceDiagram
    participant OA as 🎯 Orchestrator
    participant SA as 🔬 Emotion Analysis Agent
    participant MPA as 🗺️ Director Agent
    participant GE as 🎮 Game Engine
    participant MA as 🧠 Emotion Analysis Agent

    Note over OA: 💭 THOUGHT: EmotionAnalysis received.<br/>Need to update environment.

    OA->>MPA: EmotionAnalysis: dominant=sadness,<br/>intensity=0.65 + current_time

    Note over MPA: 💭 THOUGHT: Sadness intensity 0.65 =><br/>map_theme=rainy, music=sad_general.<br/>Time is 23:30 => add night overlay.

    Note over MPA: 🎬 ACTION: Compose MapCommand.

    MPA-->>OA: MapCommand:<br/>map_theme=rainy,<br/>music_track=sad_general,<br/>effects=[light_rain, glowing_mushrooms, fireflies]

    OA->>GE: MapCommand (apply environment changes)
    GE-->>OA: Applied successfully

    Note over OA: ... later, after therapy resolves ...

    OA->>MPA: EmotionAnalysis: dominant=anticipation,<br/>intensity=0.4

    Note over MPA: 🎬 ACTION: Mood improved =><br/>transition to bit_sunny with fog-clearing.

    MPA-->>OA: MapCommand:<br/>map_theme=bit_sunny,<br/>music_track=motivated,<br/>effects=[fog_clearing, light_beam]

    OA->>GE: MapCommand (transition)
```

### 5.4 Detailed I/O Specification

| Direction | From → To | Payload Type | Content | Purpose |
|---|---|---|---|---|
| → | Orchestrator → Director Agent | `EmotionAnalysis` + `time` | Emotion state + real-world time | Director Agent decides environment |
| ← | Director Agent → Orchestrator | `MapCommand` | Theme + music + effects | Instructions for game engine |
| → | Orchestrator → Game Engine | `MapCommand` | Direct engine command | Apply visual/audio changes |

---

## 6. Feature 4 — Crisis Hotline & Professional Referral

### 6.1 Overview

When the Emotion Analysis Agent detects a **red flag** (self-harm ideation, suicidal thoughts, extreme distress), the system activates the Director Agent. The protocol prioritizes emotional stabilization first, then gently suggests professional help.

### 6.2 Red Flag Detection Criteria

| Signal Type | Example Phrases | Action |
|---|---|---|
| Self-harm ideation | "muốn tự làm đau mình", "cắt tay" | Immediate `CRISIS` state |
| Suicidal thoughts | "không muốn sống nữa", "chết đi cho rồi" | Immediate `CRISIS` state |
| Extreme hopelessness | "không ai cần mình", "cuộc đời vô nghĩa" | `CRISIS` if intensity >= 0.8 |
| Violent ideation | "muốn đánh", "muốn phá hết" | `CRISIS` state + careful de-escalation |

### 6.3 Crisis Management Flow (ReAct Cycle)

```mermaid
sequenceDiagram
    participant P as 🎮 Player
    participant EA as 🗣️ Director Agent
    participant OA as 🎯 Orchestrator
    participant SA as 🔬 Emotion Analysis Agent
    participant RA as 🚨 Director Agent
    participant MA as 🧠 Emotion Analysis Agent
    participant HC as 🏥 Hotline Center API

    P->>EA: PlayerMessage: "Tui không muốn sống nữa..."
    EA->>OA: Forward PlayerMessage

    OA->>SA: Analyze (URGENT)
    SA-->>OA: EmotionAnalysis:<br/>dominant=sadness, intensity=0.95,<br/>is_red_flag=true,<br/>cognitive_distortion=null

    Note over OA: 🚨 THOUGHT: RED FLAG DETECTED.<br/>Immediate state transition to CRISIS.<br/>Activate Director Agent.

    OA->>OA: StateTransition to CRISIS
    OA->>MA: Log red_flag event with full context
    OA->>RA: EmotionAnalysis (red_flag=true) + player_context

    Note over RA: 💭 THOUGHT: Priority 1: Stabilize emotion.<br/>Do NOT try to solve the problem.<br/>Validate feelings. Use what/how questions,<br/>never why. Check for comfort topics.

    RA->>MA: Query: type=comfort_topics, player_id
    MA-->>RA: comfort_topics=[painting, pet cat],<br/>positive_memories=[painting contest win]

    Note over RA: 🎬 ACTION: Compose stabilization response.<br/>Acknowledge emotion, validate,<br/>gently bridge to comfort topic.

    RA-->>OA: stabilization_prompt + strategy:<br/>validate_first, bridge_to_comfort_topic=painting,<br/>stabilized=false

    OA->>EA: instruction: Use CRISIS protocol.<br/>Validate emotion. Do NOT question motives.<br/>Bridge to painting topic. + Director Agent prompt

    EA->>P: AgentResponse:<br/>"Tui nghe bạn nói vậy,<br/>lòng tui đau lắm...<br/>Cảm ơn bạn đã tin tưởng nói cho tui nghe.<br/>Bạn đang cảm thấy như thế nào<br/>ngay lúc này?"

    loop Until stabilized
        P->>EA: PlayerMessage (emotional sharing)
        EA->>OA: Forward
        OA->>SA: Re-analyze
        SA-->>OA: EmotionAnalysis (updated)
        OA->>RA: Updated EmotionAnalysis
        RA-->>OA: Updated stabilization_prompt
        OA->>EA: Updated instruction
        EA->>P: Therapeutic response
    end

    Note over OA: 🔍 OBSERVATION: Emotion intensity<br/>dropped to 0.45. Player is calmer.

    RA->>RA: stabilized = true

    Note over RA: 🎬 ACTION: Suggest professional help<br/>using gentle, non-pressuring language.

    RA-->>OA: suggest_referral=true,<br/>referral_message=(gentle suggestion text)

    OA->>EA: instruction: Deliver referral suggestion
    EA->>P: AgentResponse:<br/>"Nghe bạn tâm sự nãy giờ,<br/>tui nhẹ lòng hơn vì bạn đã bình tĩnh lại.<br/>Nhưng bạn biết đó, tui chỉ là Guardian<br/>của khu rừng này thôi.<br/>Có những chuyên gia thực thụ có thể<br/>giúp bạn sâu sắc hơn nữa.<br/>Bạn có muốn tui kết nối<br/>để trò chuyện cùng họ không?<br/>Tui vẫn ở đây đợi bạn mà."

    alt Player accepts referral
        P->>EA: "Ừ, giúp tui đi"
        OA->>RA: player_accepted=true
        RA->>HC: Query: location=player_location, sort_by=nearest
        HC-->>RA: CenterInfo[] (list of centers)
        RA-->>OA: HotlineReferral:<br/>suggested_centers=[...], stabilized=true
        OA->>EA: Display center list to player
        EA->>P: List of nearest counseling centers
        OA->>MA: Log referral event
    else Player declines
        P->>EA: "Thôi, tui ổn rồi"
        OA->>RA: player_declined=true
        RA-->>OA: continue_monitoring=true
        OA->>OA: StateTransition: CRISIS to COMFORT_DEEP
        Note over OA: Continue therapy, monitor closely.
    end
```

### 6.4 Detailed I/O Specification

| Direction | From → To | Payload Type | Content | Purpose |
|---|---|---|---|---|
| → | Orchestrator → Director Agent | `EmotionAnalysis` (red_flag=true) + context | Crisis trigger data | Activate crisis protocol |
| → | Director Agent → Emotion Analysis Agent | `Query { type: "comfort_topics" }` | Player ID | Retrieve safe topics for de-escalation |
| ← | Emotion Analysis Agent → Director Agent | `{ comfort_topics, positive_memories }` | Known safe/happy topics | Material for de-escalation dialogue |
| ← | Director Agent → Orchestrator | `{ stabilization_prompt, stabilized, strategy }` | De-escalation prompt + status | Guide Director Agent's crisis response |
| → | Director Agent → Hotline Center API | `{ location, sort_by }` | Player location | Find nearest counseling centers |
| ← | Hotline Center API → Director Agent | `CenterInfo[]` | List of counseling centers | Display to player |
| ← | Director Agent → Orchestrator | `HotlineReferral` | Centers + trigger reason + status | Final referral package |
| → | Orchestrator → Emotion Analysis Agent | `ReferralLog` | Referral event details | Persist to `referral_history` table |

---

## 7. Agent Summary Table

| # | Agent Name | Role and Responsibility | Input (Payload Types) | Output (Payload Types) | Tools / Resources | ReAct Behavior |
|---|---|---|---|---|---|---|
| 1 | **Orchestrator** | Central state machine and task router. Manages the 2 Loops (Analysis Loop → Planning Loop). | `PlayerMessage`, `JSON_1`, `JSON_2` | Routes messages, sends feedback on Fail | FSM engine | Manages step-by-step logic and calls other agents |
| 2 | **Emotion Analysis Agent** | Analyzes player text based on Plutchik's Wheel (9 metrics). Saves context. Detects distortions & red flags. | `PlayerMessage` | `JSON_1 { plutchik, dominant, red_flag, distortion, context }` | Plutchik classifier model, Database | Parses text → Classifies emotion + Saves memory → Output JSON_1 |
| 3 | **Director Agent** | Receives verified analysis to generate prompt & dialogue, selects therapy method, suggests referral, and updates weather/music. | `JSON_1` | `JSON_2 { dialogue, map_theme, music, effects, intent }` | Therapy protocols, Map themes | Evaluates JSON_1 → Generates dialogue / environment / therapy / crisis response → Output JSON_2 |
| 4 | **Verified Agent** | Safety check for JSON_1 (Analysis) and JSON_2 (Dialogue/Plan). | `JSON_1` or `JSON_2` | `VerificationResult { is_approved, feedback }` | Safety guidelines, Therapeutic boundary constraints | Checks payload → Pass or Fail with feedback |

---|---|---|---|---|---|---|
| 1 | **Orchestrator Agent** | Central state machine and task router. Manages FSM transitions, dispatches work to specialized agents, aggregates results. | `PlayerMessage`, `EmotionAnalysis`, `TherapyDecision`, `MapCommand`, `HotlineReferral`, `MemorySummary` | `StateTransition`, routing commands to all agents | FSM engine, Agent registry, Task queue | **Thought:** evaluate state + emotion → **Action:** route to correct agents → **Observation:** collect results and decide next state |
| 2 | **Director Agent** (Guardian) | Player-facing LLM — generates all dialogue the player sees. Persona: a warm forest guardian and close friend. | `Instruction + prompt` from Orchestrator, `TherapyDecision`, `evidence[]`, `conversation_history` | `AgentResponse { text, tone, intent }` | LLM API (strong language model), Persona prompt template, Conversation history buffer | **Thought:** interpret instruction + context → **Action:** generate natural dialogue → **Observation:** player's next message is the observation |
| 3 | **Emotion Analysis Agent** | Analyzes player text for emotional content using Plutchik's Wheel. Detects cognitive distortions and red flags. | `PlayerMessage { text }` | `EmotionAnalysis { plutchik_scores, dominant_emotion, intensity, is_red_flag, cognitive_distortion }` | Plutchik classifier model, Red-flag keyword detector, Cognitive distortion classifier | **Thought:** parse linguistic features → **Action:** classify emotions and distortions → **Observation:** output structured analysis |
| 4 | **Emotion Analysis Agent** | Manages all persistent player data — profile, daily memories, therapy sessions. Provides evidence retrieval. | `ProfileUpdate`, `Query`, `MemorySummary`, `TherapySession`, `ReferralLog` | `{ evidence[], missing_fields, recent_topics, comfort_topics }` | Database CRUD layer, Text summarizer (for daily digests), Vector search (for semantic evidence retrieval) | **Thought:** interpret query intent → **Action:** read/write database → **Observation:** return structured results |
| 5 | **Director Agent** | Selects appropriate therapeutic method (CBT/ACT/Casual) based on emotion analysis and available evidence. Generates therapy-guided prompts. | `EmotionAnalysis`, `evidence[]`, `player_context` | `TherapyDecision { method, rationale, guided_prompt, evidence_refs }` | CBT protocol templates, ACT protocol templates, Distortion-to-method mapping | **Thought:** evaluate distortion type + evidence availability → **Action:** select method + compose guided prompt → **Observation:** Orchestrator applies decision |
| 6 | **Director Agent** | Translates emotional state into game environment parameters — map theme, music, visual effects. | `EmotionAnalysis`, `current_time` | `MapCommand { map_theme, music_track, effects[] }` | Emotion-to-theme mapping table, Time-of-day overlay rules | **Thought:** map emotion to theme → **Action:** compose MapCommand with effects → **Observation:** game engine applies changes |
| 7 | **Director Agent** | Manages crisis situations — emotional stabilization and professional referral. Only activated on red-flag events. | `EmotionAnalysis` (red_flag=true), `comfort_topics`, `player_context` | `{ stabilization_prompt, stabilized, strategy }`, `HotlineReferral` | Crisis protocol guidelines, Hotline Center API, De-escalation prompt templates | **Thought:** assess crisis severity → **Action:** generate stabilization prompt / suggest referral → **Observation:** monitor emotion until stabilized |
| 8 | **Verified Agent** | Reviews generated dialogue to ensure it is safe, empathetic, and follows therapeutic guidelines. Rejects harmful or off-topic outputs. | `AgentResponse` (draft), `TherapyDecision`, `PlayerMessage` | `VerificationResult { is_approved, feedback }` | Safety guidelines, Therapeutic boundary constraints, Toxic speech detector | **Thought:** check text against instructions/safety → **Action:** approve or reject with feedback → **Observation:** return result to Orchestrator |

---

## 8. Database Schema

Dưới đây là thiết kế tối ưu nhất cho hệ thống **Healing Forest** của bạn, chia thành 4 bảng chính.

Database development

---

### BẢNG 1: `players` (Hồ sơ người chơi - Persistent Memory)

*Bảng này lưu trữ "Nhân dạng" và các đặc tính cố định của người chơi. Tương đương với hồ sơ bệnh án.*

| **Tên Cột (Nhãn)** | **Kiểu Dữ Liệu** | **Mô Tả (Chức năng)** |
| --- | --- | --- |
| **`player_id`** | `UUID` (PK) | Khóa chính, ID duy nhất của người chơi. |
| **`nickname`** | `Text` | Tên người chơi muốn được Guardian gọi. |
| **`preferred_pronoun`** | `Text` | Đại từ xưng hô (VD: Cậu/Mình, Em/Anh). |
| **`healing_goal`** | `Text` | Mục tiêu cốt lõi khi chơi (VD: Giảm stress, Tìm sự tự tin). |
| **`bonding_level`** | `Integer` | Cấp độ thân thiết giữa user và Guardian (Level 1-10). |
| **`psychological_profile`** | `JSONB` | Lưu các nhãn Tâm lý linh hoạt: `{"traits": ["hướng nội"], "motivations": ["an toàn"], "coping_mechanisms": ["trốn tránh"]}`. |
| **`implicit_facts`** | `JSONB` | Lưu các Fact đời sống (Mem0 bóc tách): `{"hobbies": ["nghe nhạc"], "dislikes": ["bị ép buộc"], "occupation": "Sinh viên"}`. |
| **`created_at`** | `Timestamp` | Ngày tạo tài khoản / Bắt đầu chơi. |

---

### BẢNG 2: `therapy_sessions` (Nhật ký Phiên - Long-Term Archival)

*Mỗi lần người chơi vào game chat rồi thoát ra được tính là 1 phiên (session). Bảng này lưu tóm tắt để AI đọc lại bối cảnh ngày hôm trước.*

| **Tên Cột (Nhãn)** | **Kiểu Dữ Liệu** | **Mô Tả (Chức năng)** |
| --- | --- | --- |
| **`session_id`** | `UUID` (PK) | Khóa chính của phiên chat. |
| **`player_id`** | `UUID` (FK) | **(Liên kết với Bảng `players`)** - Phiên này của ai? |
| **`started_at`** | `Timestamp` | Thời gian bắt đầu chat. |
| **`ended_at`** | `Timestamp` | Thời gian kết thúc chat. |
| **`session_summary`** | `Text` | AI tự tóm tắt: "Hôm nay user kể chuyện cãi nhau với đồng nghiệp, đã bình tĩnh lại vào cuối buổi". |
| **`outcome_status`** | `Text` | Kết quả phiên: `resolved` (Ổn thỏa) hoặc `escalated` (Nặng hơn/Cần chú ý). |
| **`intervention_used`** | `Text` | Phương pháp AI đã dùng (VD: Socratic Questioning, Validation). |
| **`is_successful`** | `Boolean` | Phương pháp can thiệp đó có hiệu quả không? (True/False). |

---

### BẢNG 3: `emotion_and_crisis_logs` (Nhật ký Cảm xúc - Long-Term Analytics)

*Bảng này không lưu text chat, mà lưu lại các "Bức tranh cảm xúc" (Snapshots) để vẽ biểu đồ và theo dõi các cờ đỏ (Red flags).*

| **Tên Cột (Nhãn)** | **Kiểu Dữ Liệu** | **Mô Tả (Chức năng)** |
| --- | --- | --- |
| **`log_id`** | `UUID` (PK) | Khóa chính của bản ghi. |
| **`session_id`** | `UUID` (FK) | **(Liên kết với Bảng `therapy_sessions`)** - Cảm xúc này thuộc phiên nào? |
| **`player_id`** | `UUID` (FK) | **(Liên kết với Bảng `players`)** - Của user nào? |
| **`plutchik_scores`** | `JSONB` | Điểm số 8 cảm xúc: `{"joy": 0.2, "sadness": 0.8, "anger": 0.5...}`. |
| **`crisis_level`** | `Text` | Mức độ rủi ro lúc đó: `Low`, `Medium`, `High_Risk`. |
| **`trigger_event`** | `Text` | Sự kiện châm ngòi (nếu có): VD "Sếp mắng trước mặt khách hàng". |
| **`cognitive_distortion`** | `Text` | Lỗi tư duy AI phát hiện: VD "Catastrophizing" (Trầm trọng hóa). |
| **`logged_at`** | `Timestamp` | Thời điểm ghi nhận. |

---

### BẢNG 4: `vector_memories` (Kho lưu trữ Ý nghĩa - Long-Term Semantic)

*(Lưu ý: Nếu bạn cài Mem0 thẳng vào Supabase, Mem0 sẽ tự động tạo bảng này bằng plugin `pgvector`. Bạn không cần tự tạo bằng tay, nhưng cần hiểu cấu trúc của nó).*

| **Tên Cột (Nhãn)** | **Kiểu Dữ Liệu** | **Mô Tả (Chức năng)** |
| --- | --- | --- |
| **`memory_id`** | `UUID` (PK) | Khóa chính của ký ức. |
| **`player_id`** | `UUID` (FK) | **(Liên kết với Bảng `players`)** - Ký ức của ai? |
| **`content`** | `Text` | Câu chữ thô: "Ngày 15/4, user đã rất dũng cảm thuyết trình bảo vệ đồ án". |
| **`embedding`** | `Vector` | Dãy số toán học (VD: `[0.012, -0.045, ...]`) dùng để AI tìm kiếm theo ngữ nghĩa (Semantic search). |
| **`metadata`** | `JSONB` | Gắn nhãn phân loại: `{"type": "bonding_milestone"}` hoặc `{"type": "major_life_event"}`. |

---

### 🔗 Sơ đồ Liên kết (Relationships / Foreign Keys) trong Supabase

Để quản lý dữ liệu không bị rác (VD: Xóa một người chơi thì toàn bộ nhật ký của họ cũng phải biến mất), bạn thiết lập liên kết (Foreign Key - FK) như sau:

1. **`players` (1) ──── (N) `therapy_sessions`**
    - *Ý nghĩa:* Một người chơi có nhiều phiên trị liệu.
    - *Setup Supabase:* Tại bảng `therapy_sessions`, cột `player_id` trỏ về `players(player_id)`. Bật tính năng **Cascade Delete** (Xóa player -> tự động xóa hết sessions của họ).
2. **`therapy_sessions` (1) ──── (N) `emotion_and_crisis_logs`**
    - *Ý nghĩa:* Trong một buổi chat dài 30 phút, AI có thể chốt (log) cảm xúc 3-4 lần.
    - *Setup Supabase:* Cột `session_id` trong bảng logs trỏ về `therapy_sessions(session_id)`. Bật **Cascade Delete**.
3. **`players` (1) ──── (N) `vector_memories`**
    - *Ý nghĩa:* Trí nhớ (Vector) bám theo người chơi suốt đời, không phụ thuộc vào từng phiên chat.
    - *Setup Supabase:* Cột `player_id` trong bảng memories trỏ về `players(player_id)`.

---

## 9. State Management Mechanism

### 9.1 Finite State Machine (FSM) Diagram

```mermaid
stateDiagram-v2
    [*] --> REGISTRATION: Player opens game

    REGISTRATION --> ONBOARDING: Account created successfully
    ONBOARDING --> CASUAL_CHAT: Onboarding questions completed

    CASUAL_CHAT --> CASUAL_CHAT: Normal conversation<br/>emotion intensity below 0.4

    CASUAL_CHAT --> COMFORT_LIGHT: Mild negative emotion detected<br/>0.4 leq intensity below 0.6
    COMFORT_LIGHT --> CASUAL_CHAT: Player mood recovers<br/>confirmed by player
    COMFORT_LIGHT --> COMFORT_DEEP: Emotion escalates<br/>intensity geq 0.6

    CASUAL_CHAT --> COMFORT_DEEP: Strong negative emotion detected<br/>intensity geq 0.6, no red flag
    COMFORT_DEEP --> CASUAL_CHAT: Therapy resolved<br/>confirmed by player
    COMFORT_DEEP --> CRISIS: Red flag detected at any point<br/>is_red_flag = true

    CASUAL_CHAT --> CRISIS: Red flag detected<br/>is_red_flag = true
    COMFORT_LIGHT --> CRISIS: Red flag detected<br/>is_red_flag = true

    CRISIS --> STABILIZING: Director Agent activated<br/>de-escalation begins
    STABILIZING --> REFERRAL_OFFERED: Player emotionally stabilized<br/>intensity drops below 0.5
    REFERRAL_OFFERED --> REFERRAL_ACCEPTED: Player accepts referral<br/>center list displayed
    REFERRAL_OFFERED --> COMFORT_DEEP: Player declines referral<br/>continue monitoring
    REFERRAL_ACCEPTED --> CASUAL_CHAT: Referral completed<br/>session logged

    note right of COMFORT_DEEP
        Therapy methods:
        CBT (distortion detected)
        ACT (unchangeable reality)
        Interleaved as needed
    end note

    note right of CRISIS
        HIGHEST PRIORITY STATE
        All other processes paused
        Emotion re-analyzed every turn
        Never ask why
    end note

    note left of CASUAL_CHAT
        Profile collection continues
        in background via target
        info checklist tracking
    end note
```

### 9.2 State Transition Rules

| From State | To State | Trigger Condition | Agents Involved | Logged To |
|---|---|---|---|---|
| `REGISTRATION` | `ONBOARDING` | Account successfully created | Orchestrator, Emotion Analysis Agent | `player_profiles` |
| `ONBOARDING` | `CASUAL_CHAT` | All required onboarding fields collected | Orchestrator, Director Agent, Emotion Analysis Agent | `player_profiles` |
| `CASUAL_CHAT` | `COMFORT_LIGHT` | `intensity in [0.4, 0.6)` AND `is_red_flag = false` | Orchestrator, Emotion Analysis Agent | `state_snapshots` |
| `CASUAL_CHAT` | `COMFORT_DEEP` | `intensity >= 0.6` AND `is_red_flag = false` | Orchestrator, Emotion Analysis Agent, Director Agent | `state_snapshots`, `therapy_sessions` |
| `CASUAL_CHAT` | `CRISIS` | `is_red_flag = true` | Orchestrator, Emotion Analysis Agent, Director Agent | `state_snapshots`, `emotion_analyses` |
| `COMFORT_LIGHT` | `CASUAL_CHAT` | Player confirms feeling better | Orchestrator, Director Agent | `state_snapshots` |
| `COMFORT_LIGHT` | `COMFORT_DEEP` | `intensity` increases to >= 0.6 | Orchestrator, Emotion Analysis Agent | `state_snapshots`, `therapy_sessions` |
| `COMFORT_LIGHT` | `CRISIS` | `is_red_flag = true` | Orchestrator, Emotion Analysis Agent, Director Agent | `state_snapshots`, `emotion_analyses` |
| `COMFORT_DEEP` | `CASUAL_CHAT` | Therapy resolved + player confirms | Orchestrator, Director Agent, Director Agent, Director Agent | `therapy_sessions` |
| `COMFORT_DEEP` | `CRISIS` | `is_red_flag = true` during therapy | Orchestrator, Emotion Analysis Agent, Director Agent | `state_snapshots`, `therapy_sessions` |
| `CRISIS` | `STABILIZING` | Director Agent activated | Orchestrator, Director Agent | `state_snapshots` |
| `STABILIZING` | `REFERRAL_OFFERED` | Emotion stabilized (`intensity < 0.5`) | Director Agent, Emotion Analysis Agent | `state_snapshots` |
| `REFERRAL_OFFERED` | `REFERRAL_ACCEPTED` | Player accepts referral | Director Agent | `referral_history` |
| `REFERRAL_OFFERED` | `COMFORT_DEEP` | Player declines referral | Orchestrator, Director Agent | `referral_history`, `state_snapshots` |
| `REFERRAL_ACCEPTED` | `CASUAL_CHAT` | Referral process completed | Orchestrator | `referral_history` |

### 9.3 Error Recovery (State Replay)

```
Error Detection & Replay Protocol:
  1. Agent detects anomaly (e.g., Emotion Analysis Agent misclassifies emotion)
  2. System logs STATE_SNAPSHOT with is_error = true
  3. context_data preserves: player_message, agent_outputs, state
  4. Developer/system can:
     a. Load snapshot by snapshot_id
     b. Re-execute the failed agent with corrected parameters
     c. Resume FSM from that exact state
  5. New result replaces the erroneous one, session continues
```

---

## 10. Optimization & Latency Mitigation

### 10.1 The Problem: Sequential Agent Pipeline Latency

In a naive sequential implementation, every player message triggers a chain of LLM API calls:

```
Sequential Pipeline (UNOPTIMIZED):
  Player Message
    → Emotion Analysis Agent       (~1.0s)   LLM call #1
    → Emotion Analysis Agent           (~0.5s)   DB query
    → Director Agent          (~1.5s)   LLM call #2 (only in therapy states)
    → Director Agent             (~2.5s)   LLM call #3 (longest — generates full text)
    → Verified Agent         (~1.5s)   LLM call #4
    → Player sees response
  ─────────────────────────────────
  Total wall time: ~6–8 seconds per turn ❌
```

> **Target:** Time-to-first-token ≤ 1.5 seconds for the player.

### 10.2 Strategy 1 — Async Parallel Execution

The Emotion Analysis Agent and Emotion Analysis Agent have **zero dependencies on each other**. They both only need the `PlayerMessage` as input. Run them concurrently using `asyncio.gather()`.

```python
# Orchestrator — parallel fan-out
sentiment_task = asyncio.create_task(sentiment_agent.analyze(player_message))
memory_task = asyncio.create_task(memory_agent.query_context(player_id, query_type))

# Wait for both results simultaneously
emotion_analysis, memory_context = await asyncio.gather(sentiment_task, memory_task)
```

**Savings:** `max(1.0s, 0.5s) = 1.0s` instead of `1.0s + 0.5s = 1.5s`. Saves **~0.5s**.

Additionally, `Director Agent` runs as a **fire-and-forget background task** — its output (`MapCommand`) does not block the chat response. The game engine picks it up asynchronously.

```python
# Director Agent runs in background — does NOT block chat response
asyncio.create_task(map_agent.update_environment(emotion_analysis, current_time))
```

### 10.3 Strategy 2 — Verifier Fusion into Director Agent System Prompt

The standalone `Verified Agent` is the single biggest latency bottleneck it adds (1.5s+ per turn, and potentially 2–3x if it rejects and triggers rewrites).

**Solution:** Merge the Verifier's rules directly into the Director Agent's **System Prompt** as hard constraints. The Director Agent self-enforces safety during generation instead of relying on a separate post-check.

```
Director Agent System Prompt (with embedded Verifier rules):

  You are the Forest Guardian... [persona prompt]

  ## MANDATORY OUTPUT CONSTRAINTS (Verifier Rules)
  1. NEVER use harmful, offensive, or triggering language.
  2. NEVER diagnose the player or offer medical/psychiatric advice.
  3. ALWAYS maintain a warm, empathetic tone — not clinical or cold.
  4. If in CBT mode: follow the guided_prompt exactly — challenge
     the distortion using provided evidence, do NOT invent evidence.
  5. If in ACT mode: validate without rebuttal, defuse attachment.
  6. NEVER ask "why" during crisis states.
  7. Keep responses under 120 words.
```

**Impact:**
- Removes 1 full LLM call per turn (**-1.5s**).
- Eliminates the rejection-rewrite loop entirely.
- The standalone `Verified Agent` is kept as an **optional offline audit tool** for quality reviews, not in the real-time hot path.

### 10.4 Strategy 3 — Tiered LLM Model Selection

Not every Agent needs the most powerful (and slowest) model. Use fast, cheap models for structured/analytical tasks and reserve premium models for creative text generation.

| Agent | Task Type | Recommended Model Tier | Approx. Latency |
|---|---|---|---|
| **Emotion Analysis Agent** | Structured classification (JSON output) | 🟢 Fast/Cheap: `Gemini 2.0 Flash`, `GPT-4o-mini`, `Claude Haiku` | ~0.3–0.5s |
| **Director Agent** | Decision logic + template selection | 🟢 Fast/Cheap: `Gemini 2.0 Flash`, `GPT-4o-mini` | ~0.5–0.8s |
| **Director Agent** | Simple lookup/mapping (can be rule-based, no LLM needed) | ⚪ No LLM: Pure Python logic | ~0.01s |
| **Emotion Analysis Agent** | DB query + summarization | 🟡 Mid: `Gemini 2.0 Flash` (for summarization only) | ~0.3–0.5s |
| **Director Agent** | Creative text generation (player-facing) | 🔴 Premium: `Gemini 2.5 Pro`, `Claude Sonnet`, `GPT-4o` | ~1.5–2.5s |

**Impact:** Total LLM wall time drops significantly because analytical agents respond 3–5x faster than the main Director Agent.

### 10.5 Strategy 4 — Response Streaming (SSE)

The Director Agent's output should be **streamed** token-by-token to the Unity client using **Server-Sent Events (SSE)**. The player sees text appearing character-by-character starting at ~1s, rather than waiting 6s for the entire block.

```python
# FastAPI streaming endpoint
from fastapi.responses import StreamingResponse

@app.post("/chat/stream")
async def chat_stream(request: ChatRequest):
    async def generate():
        # Step 1: Run Sentiment + Memory in parallel (fast)
        emotion, memory = await asyncio.gather(
            sentiment_agent.analyze(request.text),
            memory_agent.query_context(request.player_id)
        )

        # Step 2: Therapy decision (if needed, fast model)
        therapy = await therapy_agent.decide(emotion, memory) if needs_therapy(emotion) else None

        # Step 3: Stream Director Agent response token by token
        async for token in echo_agent.stream_response(emotion, memory, therapy):
            yield f"data: {json.dumps({'type': 'token', 'text': token})}\n\n"

        # Step 4: Fire-and-forget map update
        map_cmd = await map_agent.update(emotion)
        yield f"data: {json.dumps({'type': 'map_command', 'data': map_cmd})}\n\n"

        yield "data: {\"type\": \"done\"}\n\n"

    return StreamingResponse(generate(), media_type="text/event-stream")
```

**Impact:** Time-to-first-token drops from ~6s to **~1–1.5s**. The player perceives the response as instant.

### 10.6 Strategy 5 — UX Illusion (Unity-Side)

While the backend processes (1–1.5s for Sentiment + Memory before Echo starts streaming), Unity shows contextual "thinking" animations:

| Backend Phase | Duration | Unity Shows |
|---|---|---|
| Sentiment + Memory (parallel) | ~0.5–1s | Guardian closes eyes, sparkle animation: *"Đang lắng nghe..."* |
| Director Agent starts streaming | Token 1 arrives | Chat bubble appears, text types out character-by-character |
| Director Agent (background) | ~0.3s | Smooth weather/color transition (0.5s CSS/shader lerp) |

This creates the illusion that the Guardian is **"thinking and then speaking"** rather than the system being slow.

### 10.7 Optimized Pipeline Summary

```
Optimized Pipeline:
  Player Message
    → [PARALLEL] Emotion Analysis Agent (Flash, ~0.3s) + Emotion Analysis Agent (~0.3s)
    → Director Agent (Flash, ~0.5s — only if intensity ≥ 0.6)
    → Director Agent STREAMING (Pro model, first token at ~1.0s)
    → [BACKGROUND] Director Agent (pure logic, ~0.01s)
  ─────────────────────────────────────────────────────────
  Time-to-first-token: ~1.0–1.5s ✅
  Full response complete: ~3–4s ✅ (but player sees text streaming immediately)

CASUAL_CHAT path (most common):
  Sentiment (0.3s) + Memory (0.3s)  →  Echo stream (1.0s first token)
  = ~1.0s to first visible text ✅

THERAPY path:
  Sentiment (0.3s) + Memory (0.3s)  →  Therapy (0.5s)  →  Echo stream (1.0s)
  = ~1.5s to first visible text ✅
```

```mermaid
sequenceDiagram
    participant P as 🎮 Player
    participant API as ⚡ FastAPI
    participant SA as 🔬 Sentiment (Flash)
    participant MA as 🧠 Emotion Analysis Agent
    participant TA as 💊 Therapy (Flash)
    participant EA as 🗣️ Echo (Pro, Streaming)
    participant MPA as 🗺️ Map (Logic)
    participant GE as 🎮 Game Engine

    P->>API: POST /chat/stream { text }

    par Parallel Fan-Out (~0.3s)
        API->>SA: Analyze emotion
        API->>MA: Query context
    end

    SA-->>API: EmotionAnalysis
    MA-->>API: MemoryContext

    Note over API: Therapy needed?<br/>(only if intensity ≥ 0.6)

    opt Therapy Path
        API->>TA: EmotionAnalysis + evidence
        TA-->>API: TherapyDecision (~0.5s)
    end

    API->>EA: Generate response (STREAM)

    loop Token-by-token
        EA-->>API: token
        API-->>P: SSE: { type: token, text }
    end

    Note over P: Player sees text appearing<br/>from ~1.0s onwards ✅

    par Background (non-blocking)
        API->>MPA: EmotionAnalysis + time
        MPA-->>API: MapCommand
        API-->>GE: Apply environment change
    end
```

---

> **Document End** — This architecture serves as the technical blueprint for implementing the Empathy feature using a ReAct multi-agent framework. All inter-agent communication conforms to the unified message envelope, and every state transition is logged for debuggability and replay. Section 10 provides critical optimization strategies that must be implemented from Day 1 to ensure acceptable response latency.

## 11. Memory Architecture & Subsystems

To maintain a highly personalized empathic companion that "survives new chats" and consistently tailors its responses to the user, the Healing Forest system relies heavily on three interconnected types of memory.

### 11.1 Short-Term Memory (Session Context)
- **Role:** The immediate "working memory" of the conversation.
- **What it stores:** The last 10-20 interaction turns between the player and the Director Agent.
- **How it works:** Managed by the **Orchestrator**. When the player sends a message, rather than sending it in isolation, the Orchestrator packages the message into a context window array. It then passes this array as part of JSON_1 (to the Emotion Analysis Agent) and JSON_2 generation (to the Director Agent).
- **Core Value:** It ensures the AI doesn't forget context mid-conversation, allowing it to understand anaphora ("nó", "chuyện đó") and provide fluid, continuous dialogue.

### 11.2 Persistent Memory (Player Profile)
- **Role:** The foundational identity and static context of the player.
- **What it stores:** 
  - *Explicit facts:* Gender, age, pronouns, self-description (collected during Onboarding).
  - *Implicit traits:* Hobbies, education status, occupation, dislikes (extracted dynamically during casual chat).
- **How it works:** Whenever the user shares a personal fact, the **Emotion Analysis Agent** recognizes it and updates the player_profiles table array. When initiating a new chat on a different day, this data is pre-loaded so the Director Agent "remembers" the user.
- **Core Value:** Personalization. This is what allows the game to "survive new chats" and make every user feel like the Guardian genuinely knows them.

### 11.3 Long-Term Memory (Archival & Semantic Retrieval)
- **Role:** The deeper, historical timeline of the player's emotional journey.
- **What it stores:** Daily conversation summaries, therapy session outcomes (resolved vs escalated), plutchik emotion snapshots, and major life events mapped as vectors.
- **How it works:** Saved into daily_memories and emotion_analyses tables. The system utilizes a **Vector Database / Semantic Search** to retrieve past memories by meaning.
- **Core Value:** Therapeutic evidence. For example, if the player catastrophizes ("Tôi làm gì cũng thất bại"), the Emotion Analysis Agent can query the vector space to recall a past event ("Tháng trước bạn từng kể đã giúp bạn học xong một module khó") and supply this evidence to the Director Agent to execute a precise Cognitive Behavioral Therapy (CBT) challenge.
