import uuid
import json
from core.database import get_db_pool

async def create_session(player_id: str) -> str:
    """
    Create a new therapy session and initialize with first state snapshot.
    
    Args:
        player_id: UUID of player starting session
        
    Returns:
        session_id: UUID of newly created session
    """
    pool = await get_db_pool()
    
    # First, create therapy_sessions record
    session_query = """
        INSERT INTO therapy_sessions (player_id, started_at)
        VALUES ($1, NOW())
        RETURNING session_id
    """
    
    async with pool.acquire() as conn:
        async with conn.transaction():
            # Create session
            session_id = await conn.fetchval(session_query, player_id)
            
            # Initialize session_memo
            memo_query = """
                INSERT INTO session_memo (session_id, created_at)
                VALUES ($1, NOW())
            """
            await conn.execute(memo_query, session_id)
            
            # Create initial state snapshot (FSM start)
            state_query = """
                INSERT INTO state_snapshots (player_id, session_id, state_name, trigger_event, created_at)
                VALUES ($1, $2, 'INITIALIZED', 'session_start', NOW())
            """
            await conn.execute(state_query, player_id, session_id)
            
            return str(session_id)

async def log_state_snapshot(player_id: str, session_id: str, state_name: str,
                             previous_state: str = None, trigger_event: str = None,
                             context_data: dict = None, is_error: bool = False,
                             error_description: str = None):
    """
    Log a state machine snapshot (FSM transition) during session.
    
    Args:
        player_id: UUID of player
        session_id: UUID of session
        state_name: Current state (e.g., 'GREETING', 'ANALYZING', 'CRISIS_HANDLING')
        previous_state: Previous state name if available
        trigger_event: Event that caused transition
        context_data: JSONB context data for the transition
        is_error: Whether this is an error state
        error_description: Error message if is_error=True
    """
    pool = await get_db_pool()
    context_json = json.dumps(context_data) if context_data else None
    query = """
        INSERT INTO state_snapshots
            (player_id, session_id, state_name, previous_state, trigger_event,
             context_data, is_error, error_description, created_at)
        VALUES ($1, $2, $3, $4, $5, $6, $7, $8, NOW())
    """
    async with pool.acquire() as conn:
        await conn.execute(query, player_id, session_id, state_name,
                           previous_state, trigger_event, context_json,
                           is_error, error_description)

async def update_session_memo(session_id: str, current_emotion: str = None, 
                              crisis_level: str = None, main_topic: str = None,
                              key_entities: dict = None, trigger_event: str = None,
                              user_intent: str = None, cognitive_distortion: str = None):
    """
    Update session memo (working memory) during chat session.
    Called frequently as user's state is analyzed.
    
    Args:
        session_id: UUID of session
        current_emotion: Current detected emotion
        crisis_level: Detected crisis level (NONE, LOW, MEDIUM, HIGH, CRITICAL)
        main_topic: Main topic being discussed
        key_entities: Important entities/people mentioned
        trigger_event: Recent trigger event
        user_intent: Inferred user intent
        cognitive_distortion: Detected cognitive distortion
    """
    pool = await get_db_pool()
    
    # Build update clause dynamically for optional fields
    updates = ["updated_at = NOW()"]
    values = []
    param_idx = 1
    
    if current_emotion is not None:
        updates.append(f"current_emotion = ${param_idx}")
        values.append(current_emotion)
        param_idx += 1
    if crisis_level is not None:
        updates.append(f"crisis_level = ${param_idx}")
        values.append(crisis_level)
        param_idx += 1
    if main_topic is not None:
        updates.append(f"main_topic = ${param_idx}")
        values.append(main_topic)
        param_idx += 1
    if key_entities is not None:
        updates.append(f"key_entities = ${param_idx}")
        values.append(json.dumps(key_entities))
        param_idx += 1
    if trigger_event is not None:
        updates.append(f"trigger_event = ${param_idx}")
        values.append(trigger_event)
        param_idx += 1
    if user_intent is not None:
        updates.append(f"user_intent = ${param_idx}")
        values.append(user_intent)
        param_idx += 1
    if cognitive_distortion is not None:
        updates.append(f"cognitive_distortion = ${param_idx}")
        values.append(cognitive_distortion)
        param_idx += 1
    
    if len(values) == 0:
        return  # Nothing to update
    
    query = f"""
        UPDATE session_memo 
        SET {', '.join(updates)}
        WHERE session_id = ${param_idx}
    """
    values.append(session_id)
    
    async with pool.acquire() as conn:
        await conn.execute(query, *values)

async def get_session_state_history(session_id: str) -> list:
    """
    Retrieve full FSM state transition history for a session.
    Ordered chronologically (earliest first).
    """
    pool = await get_db_pool()
    query = """
        SELECT snapshot_id, state_name, previous_state, trigger_event,
               context_data, is_error, error_description, created_at
        FROM state_snapshots
        WHERE session_id = $1
        ORDER BY created_at ASC
    """
    async with pool.acquire() as conn:
        records = await conn.fetch(query, session_id)
        return [dict(r) for r in records]

async def end_session(session_id: str, player_id: str):
    """
    End a therapy session - mark ended_at timestamp.
    Called when user logs off or session terminates.
    """
    pool = await get_db_pool()
    query = """
        UPDATE therapy_sessions
        SET ended_at = NOW()
        WHERE session_id = $1 AND player_id = $2
    """
    async with pool.acquire() as conn:
        await conn.execute(query, session_id, player_id)
