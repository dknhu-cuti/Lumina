from core.database import get_db_pool
import json

async def create_player(username: str, password_hash: str) -> str:
    pool = await get_db_pool()
    query_accounts = """
        INSERT INTO accounts (username, password_hash)
        VALUES ($1, $2)
        RETURNING player_id
    """
    query_players = """
        INSERT INTO players (player_id, nickname, psychological_profile)
        VALUES ($1, $2, $3)
    """
    
    # Initialize 8-field profile structure
    initial_profile = {
        "pronoun": None,
        "description": None,
        "hobbies": None,
        "education": None,
        "occupation": None,
        "dislikes": None,
        "color": None,
        "family": None
    }
    
    async with pool.acquire() as conn:
        async with conn.transaction():
            player_id = await conn.fetchval(query_accounts, username, password_hash)
            await conn.execute(query_players, player_id, username, json.dumps(initial_profile))
            return str(player_id)

async def get_player_by_username(username: str) -> dict:
    pool = await get_db_pool()
    query = """
        SELECT a.player_id, a.username, a.password_hash, p.nickname
        FROM accounts a
        LEFT JOIN players p ON a.player_id = p.player_id
        WHERE a.username = $1
    """
    async with pool.acquire() as conn:
        record = await conn.fetchrow(query, username)
        if record:
            return dict(record)
        return None

async def get_player_by_id(player_id: str) -> dict:
    pool = await get_db_pool()
    query = """
        SELECT a.player_id, a.username, a.password_hash, a.last_login,
               p.nickname, p.age, p.preferred_pronoun, p.healing_goal, p.bonding_level,
               p.psychological_profile, p.implicit_facts, p.created_at, p.updated_at
        FROM accounts a
        LEFT JOIN players p ON a.player_id = p.player_id
        WHERE a.player_id = $1
    """
    async with pool.acquire() as conn:
        record = await conn.fetchrow(query, player_id)
        if record:
            return dict(record)
        return None

async def get_player_psychological_profile(player_id: str) -> dict:
    """
    Get the 8-field psychological profile for a player.
    
    Returns:
        Dict with fields: pronoun, description, hobbies, education, occupation, 
                         dislikes, color, family
    """
    pool = await get_db_pool()
    query = """
        SELECT psychological_profile
        FROM players
        WHERE player_id = $1
    """
    async with pool.acquire() as conn:
        result = await conn.fetchval(query, player_id)
        return result if result else {}

ALLOWED_PROFILE_FIELDS = {
    "nickname", "age", "preferred_pronoun", "healing_goal", "bonding_level"
}

# 8-field psychological profile fields (stored in JSONB)
PSYCHOLOGICAL_PROFILE_FIELDS = {
    "pronoun", "description", "hobbies", "education", 
    "occupation", "dislikes", "color", "family"
}

async def update_player_field(player_id: str, field: str, value) -> bool:
    """
    Update a direct player field (nickname, age, etc.)
    
    Args:
        player_id: UUID of player
        field: Field name (must be in ALLOWED_PROFILE_FIELDS)
        value: New value
        
    Returns:
        True if update successful
    """
    if field not in ALLOWED_PROFILE_FIELDS:
        raise ValueError(f"Field '{field}' is not an allowed profile field")
    pool = await get_db_pool()
    query = f"UPDATE players SET {field} = $1, updated_at = NOW() WHERE player_id = $2"
    async with pool.acquire() as conn:
        result = await conn.execute(query, value, player_id)
        return result == "UPDATE 1"

async def update_psychological_profile_field(player_id: str, field: str, value: str) -> bool:
    """
    Update a field within psychological_profile JSONB object.
    Supports 8 fields: pronoun, description, hobbies, education, occupation, dislikes, color, family
    
    Args:
        player_id: UUID of player
        field: Field within psychological_profile (must be in PSYCHOLOGICAL_PROFILE_FIELDS)
        value: New value
        
    Returns:
        True if update successful
    """
    if field not in PSYCHOLOGICAL_PROFILE_FIELDS:
        raise ValueError(f"Field '{field}' is not a valid psychological profile field")
    
    pool = await get_db_pool()
    query = """
        UPDATE players 
        SET psychological_profile = jsonb_set(psychological_profile, $1, $2),
            updated_at = NOW()
        WHERE player_id = $3
    """
    
    async with pool.acquire() as conn:
        result = await conn.execute(query, f"'{{{field}}}'", json.dumps(value), player_id)
        return result == "UPDATE 1"

async def update_implicit_facts(player_id: str, facts: dict) -> bool:
    """
    Update implicit_facts JSONB object with new facts discovered through conversation.
    Merges with existing facts.
    
    Args:
        player_id: UUID of player
        facts: Dictionary of facts to merge into implicit_facts
        
    Returns:
        True if update successful
    """
    pool = await get_db_pool()
    query = """
        UPDATE players 
        SET implicit_facts = implicit_facts || $1,
            updated_at = NOW()
        WHERE player_id = $2
    """
    
    async with pool.acquire() as conn:
        result = await conn.execute(query, json.dumps(facts), player_id)
        return result == "UPDATE 1"

