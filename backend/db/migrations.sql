-- ═══════════════════════════════════════════════════════════════════════════════
-- PHASE 1: Supabase Schema Optimization
-- ═══════════════════════════════════════════════════════════════════════════════

-- Step 1: Enable pgvector extension (for embeddings)
CREATE EXTENSION IF NOT EXISTS vector;

-- ═══════════════════════════════════════════════════════════════════════════════
-- EXISTING TABLES (from original schema)
-- ═══════════════════════════════════════════════════════════════════════════════

-- Bảng 0: accounts
CREATE TABLE IF NOT EXISTS accounts (
    player_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    username VARCHAR(255) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT NOW(),
    last_login TIMESTAMP
);

-- Bảng 1: players
CREATE TABLE IF NOT EXISTS players (
    player_id UUID PRIMARY KEY REFERENCES accounts(player_id) ON DELETE CASCADE,
    nickname VARCHAR(100),
    age INT,
    preferred_pronoun VARCHAR(50),
    healing_goal TEXT,
    bonding_level INT DEFAULT 1,
    psychological_profile JSONB DEFAULT '{}'::jsonb,
    implicit_facts JSONB DEFAULT '{}'::jsonb,
    created_at TIMESTAMP NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMP NOT NULL DEFAULT NOW()
);

-- Bảng 2: therapy_sessions
CREATE TABLE IF NOT EXISTS therapy_sessions (
    session_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    player_id UUID REFERENCES players(player_id) ON DELETE CASCADE,
    started_at TIMESTAMP NOT NULL DEFAULT NOW(),
    ended_at TIMESTAMP,
    session_summary TEXT,
    outcome_status VARCHAR(50),
    intervention_used VARCHAR(100),
    is_successful BOOLEAN,
    method VARCHAR(50),
    duration_seconds INT,
    working_memo JSONB DEFAULT '{}'::jsonb,
    created_at TIMESTAMP DEFAULT NOW()
);

-- Bảng 3: emotion_and_crisis_logs
CREATE TABLE IF NOT EXISTS emotion_and_crisis_logs (
    log_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    session_id UUID REFERENCES therapy_sessions(session_id) ON DELETE CASCADE,
    player_id UUID REFERENCES players(player_id) ON DELETE CASCADE,
    plutchik_scores JSONB,
    crisis_level VARCHAR(50),
    trigger_event TEXT,
    cognitive_distortion VARCHAR(100),
    logged_at TIMESTAMP NOT NULL DEFAULT NOW()
);

-- Bảng 4: session_memo
CREATE TABLE IF NOT EXISTS session_memo (
    session_id UUID PRIMARY KEY REFERENCES therapy_sessions(session_id) ON DELETE CASCADE,
    current_emotion VARCHAR(50),
    crisis_level VARCHAR(50),
    main_topic VARCHAR(100),
    key_entities JSONB DEFAULT '{}'::jsonb,
    trigger_event TEXT,
    user_intent VARCHAR(100),
    cognitive_distortion VARCHAR(50),
    created_at TIMESTAMP DEFAULT NOW()
);

-- Bảng 5: referral_history
CREATE TABLE IF NOT EXISTS referral_history (
    referral_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    player_id UUID REFERENCES players(player_id) ON DELETE CASCADE,
    therapy_session_id UUID REFERENCES therapy_sessions(session_id) ON DELETE SET NULL,
    triggered_at TIMESTAMP NOT NULL DEFAULT NOW(),
    trigger_reason TEXT NOT NULL,
    player_accepted BOOLEAN,
    center_name VARCHAR(200),
    center_contact VARCHAR(100),
    notes TEXT
);

-- ═══════════════════════════════════════════════════════════════════════════════
-- NEW TABLES (PHASE 1 ADDITIONS)
-- ═══════════════════════════════════════════════════════════════════════════════

-- Bảng 6: vector_memories (replaces Qdrant — for mem0 embeddings)
CREATE TABLE IF NOT EXISTS vector_memories (
    memory_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    player_id UUID NOT NULL REFERENCES players(player_id) ON DELETE CASCADE,
    content TEXT NOT NULL,
    embedding vector(384) NOT NULL,
    metadata JSONB DEFAULT '{}'::jsonb,
    created_at TIMESTAMP NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMP NOT NULL DEFAULT NOW()
);

-- Index for fast similarity search (pgvector)
CREATE INDEX IF NOT EXISTS idx_vector_memories_embedding 
ON vector_memories USING ivfflat (embedding vector_cosine_ops)
WITH (lists = 100);

-- Index for player-scoped queries
CREATE INDEX IF NOT EXISTS idx_vector_memories_player_created 
ON vector_memories(player_id, created_at DESC);

-- Bảng 7: daily_memories (short-term daily summaries)
CREATE TABLE IF NOT EXISTS daily_memories (
    memory_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    player_id UUID NOT NULL REFERENCES players(player_id) ON DELETE CASCADE,
    session_date DATE NOT NULL,
    summary_text TEXT,
    topics JSONB DEFAULT '[]'::jsonb,
    emotion_snapshot JSONB DEFAULT '{}'::jsonb,
    created_at TIMESTAMP NOT NULL DEFAULT NOW()
);

-- Index for fast daily memory retrieval
CREATE INDEX IF NOT EXISTS idx_daily_memories_player_date 
ON daily_memories(player_id, session_date DESC);

-- Bảng 8: emotion_analyses (Plutchik emotions + distortions)
CREATE TABLE IF NOT EXISTS emotion_analyses (
    analysis_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    player_id UUID NOT NULL REFERENCES players(player_id) ON DELETE CASCADE,
    session_id UUID NOT NULL REFERENCES therapy_sessions(session_id) ON DELETE CASCADE,
    plutchik_scores JSONB DEFAULT '{}'::jsonb,
    dominant_emotion VARCHAR(50),
    intensity FLOAT DEFAULT 0.0,
    is_red_flag BOOLEAN DEFAULT FALSE,
    cognitive_distortion VARCHAR(100),
    context_topic VARCHAR(100),
    trigger_message TEXT,
    analyzed_at TIMESTAMP NOT NULL DEFAULT NOW()
);

-- Indexes for emotion timeline queries
CREATE INDEX IF NOT EXISTS idx_emotion_analyses_player_analyzed 
ON emotion_analyses(player_id, analyzed_at DESC);

CREATE INDEX IF NOT EXISTS idx_emotion_analyses_session_analyzed 
ON emotion_analyses(session_id, analyzed_at DESC);

-- Index for crisis detection
CREATE INDEX IF NOT EXISTS idx_emotion_analyses_red_flag 
ON emotion_analyses(player_id, analyzed_at DESC) 
WHERE is_red_flag = TRUE;

-- Bảng 9: state_snapshots (FSM tracking for session lifecycle)
CREATE TABLE IF NOT EXISTS state_snapshots (
    snapshot_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    player_id UUID NOT NULL REFERENCES players(player_id) ON DELETE CASCADE,
    session_id UUID NOT NULL REFERENCES therapy_sessions(session_id) ON DELETE CASCADE,
    state_name VARCHAR(100) NOT NULL,
    previous_state VARCHAR(100),
    trigger_event TEXT,
    context_data JSONB DEFAULT '{}'::jsonb,
    is_error BOOLEAN DEFAULT FALSE,
    error_description TEXT,
    created_at TIMESTAMP NOT NULL DEFAULT NOW()
);

-- Index for session state history
CREATE INDEX IF NOT EXISTS idx_state_snapshots_session_created 
ON state_snapshots(session_id, created_at DESC);

-- Index for player state tracking
CREATE INDEX IF NOT EXISTS idx_state_snapshots_player_created 
ON state_snapshots(player_id, created_at DESC);

-- ═══════════════════════════════════════════════════════════════════════════════
-- PERFORMANCE INDEXES (for existing tables)
-- ═══════════════════════════════════════════════════════════════════════════════

CREATE INDEX IF NOT EXISTS idx_emotion_logs_player_logged 
ON emotion_and_crisis_logs(player_id, logged_at DESC);

CREATE INDEX IF NOT EXISTS idx_emotion_logs_session_logged 
ON emotion_and_crisis_logs(session_id, logged_at DESC);

CREATE INDEX IF NOT EXISTS idx_therapy_sessions_player_started 
ON therapy_sessions(player_id, started_at DESC);

CREATE INDEX IF NOT EXISTS idx_therapy_sessions_ended 
ON therapy_sessions(ended_at DESC) 
WHERE ended_at IS NOT NULL;

CREATE INDEX IF NOT EXISTS idx_session_memo_player 
ON session_memo(session_id, created_at DESC);

CREATE INDEX IF NOT EXISTS idx_referral_history_player_triggered 
ON referral_history(player_id, triggered_at DESC);

