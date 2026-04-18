import json
from core.database import get_db_pool

# ── daily_memories CRUD ──

async def write_daily_summary(player_id: str, session_date: str, summary_text: str,
                               topics: list = None, emotion_snapshot: dict = None):
    pool = await get_db_pool()
    emotion_json = json.dumps(emotion_snapshot) if emotion_snapshot else None
    query = """
        INSERT INTO daily_memories (player_id, session_date, summary_text, topics, emotion_snapshot)
        VALUES ($1, $2, $3, $4, $5)
        RETURNING memory_id
    """
    async with pool.acquire() as conn:
        memory_id = await conn.fetchval(query, player_id, session_date, summary_text,
                                         topics, emotion_json)
        return str(memory_id)

async def get_daily_memories(player_id: str, limit: int = 10) -> list:
    pool = await get_db_pool()
    query = """
        SELECT memory_id, player_id, session_date, summary_text, topics, emotion_snapshot, created_at
        FROM daily_memories
        WHERE player_id = $1
        ORDER BY session_date DESC
        LIMIT $2
    """
    async with pool.acquire() as conn:
        records = await conn.fetch(query, player_id, limit)
        return [dict(r) for r in records]

# ── emotion_analyses CRUD ──

async def write_emotion_analysis(player_id: str, session_id: str,
                                  joy: float, trust: float, fear: float, surprise: float,
                                  sadness: float, disgust: float, anger: float, anticipation: float,
                                  dominant_emotion: str, intensity: float,
                                  is_red_flag: bool = False, cognitive_distortion: str = None,
                                  context_topic: str = None, trigger_message: str = None):
    pool = await get_db_pool()
    
    # Build plutchik_scores JSONB object
    plutchik_scores = {
        "joy": joy,
        "trust": trust,
        "fear": fear,
        "surprise": surprise,
        "sadness": sadness,
        "disgust": disgust,
        "anger": anger,
        "anticipation": anticipation
    }
    
    query = """
        INSERT INTO emotion_analyses
            (player_id, session_id, plutchik_scores, dominant_emotion, intensity, is_red_flag,
             cognitive_distortion, context_topic, trigger_message)
        VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9)
        RETURNING analysis_id
    """
    async with pool.acquire() as conn:
        analysis_id = await conn.fetchval(
            query, player_id, session_id, json.dumps(plutchik_scores), dominant_emotion, 
            intensity, is_red_flag, cognitive_distortion, context_topic, trigger_message
        )
        return str(analysis_id)

async def get_recent_emotions(player_id: str, limit: int = 5) -> list:
    pool = await get_db_pool()
    query = """
        SELECT analysis_id, session_id, analyzed_at, dominant_emotion, intensity,
               is_red_flag, cognitive_distortion, context_topic, plutchik_scores
        FROM emotion_analyses
        WHERE player_id = $1
        ORDER BY analyzed_at DESC
        LIMIT $2
    """
    async with pool.acquire() as conn:
        records = await conn.fetch(query, player_id, limit)
        return [dict(r) for r in records]

async def query_long_term_memory(player_id: str, days_back: int = 30, limit: int = 100) -> dict:
    """
    Query long-term therapeutic memory for a player over past N days.
    Returns emotion logs and daily summaries.
    """
    pool = await get_db_pool()
    
    # Get emotion logs from past N days
    emotion_query = """
        SELECT log_id, session_id, logged_at, plutchik_scores, crisis_level, 
               trigger_event, cognitive_distortion
        FROM emotion_and_crisis_logs
        WHERE player_id = $1 AND logged_at >= NOW() - INTERVAL '%s days'
        ORDER BY logged_at DESC
        LIMIT $2
    """ % days_back
    
    # Get daily summaries
    daily_query = """
        SELECT memory_id, session_date, summary_text, topics, emotion_snapshot
        FROM daily_memories
        WHERE player_id = $1 AND session_date >= CURRENT_DATE - INTERVAL '%s days'
        ORDER BY session_date DESC
    """ % days_back
    
    async with pool.acquire() as conn:
        emotion_logs = await conn.fetch(emotion_query, player_id, limit)
        daily_summaries = await conn.fetch(daily_query, player_id)
        
        return {
            "emotion_timeline": [dict(r) for r in emotion_logs],
            "daily_summaries": [dict(r) for r in daily_summaries]
        }

async def get_crisis_red_flags(player_id: str, days_back: int = 7) -> list:
    """Query red flag emotion analyses (crisis indicators) from past N days."""
    pool = await get_db_pool()
    query = """
        SELECT analysis_id, session_id, analyzed_at, dominant_emotion, intensity,
               cognitive_distortion, context_topic, trigger_message, plutchik_scores
        FROM emotion_analyses
        WHERE player_id = $1 AND is_red_flag = TRUE 
          AND analyzed_at >= NOW() - INTERVAL '%s days'
        ORDER BY analyzed_at DESC
    """ % days_back
    
    async with pool.acquire() as conn:
        records = await conn.fetch(query, player_id)
        return [dict(r) for r in records]

# ── therapy_sessions CRUD ──

async def write_therapy_session(player_id: str, session_id: str, method: str,
                                 outcome_status: str, intervention_used: str = None,
                                 session_summary: str = None, is_successful: bool = None,
                                 duration_seconds: int = None):
    """
    Archive/update therapy session with outcomes after session completion.
    
    Args:
        player_id: UUID of player
        session_id: UUID of session
        method: Therapy method used (e.g., 'CBT', 'ACT', 'CASUAL_COMFORT')
        outcome_status: Status of session outcome (e.g., 'COMPLETED', 'TERMINATED')
        intervention_used: Specific intervention name if applicable
        session_summary: Text summary of session
        is_successful: Whether session achieved therapeutic goal
        duration_seconds: Session duration in seconds
    """
    pool = await get_db_pool()
    query = """
        UPDATE therapy_sessions
        SET method = $1, outcome_status = $2, intervention_used = $3, 
            session_summary = $4, is_successful = $5, duration_seconds = $6,
            ended_at = NOW()
        WHERE session_id = $7 AND player_id = $8
        RETURNING session_id
    """
    async with pool.acquire() as conn:
        result = await conn.fetchval(
            query, method, outcome_status, intervention_used, session_summary,
            is_successful, duration_seconds, session_id, player_id
        )
        return str(result) if result else None
