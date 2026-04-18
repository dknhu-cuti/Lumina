# Placeholder — Dev C: GET/PATCH /player/{id}/profile, POST /session/start
from fastapi import APIRouter, HTTPException
from core.models import PlayerProfile, ProfileUpdate, MapCommand
from db.player_repo import get_player_by_id
from agents.memory_repository import MockMemoryRepository

# Khởi tạo Memory Repo
memory_repo = MockMemoryRepository()

router = APIRouter()

@router.get("/{player_id}/profile", response_model=PlayerProfile)
async def get_player_profile(player_id: str):
    user = await get_player_by_id(player_id)
    if not user:
        raise HTTPException(status_code=404, detail="Player not found")
        
    profile_data = await memory_repo.get_profile(player_id) or {}
        
    return PlayerProfile(
        player_id=str(user["player_id"]),
        user_id=user["user_id"],
        username=user["username"],
        gender=profile_data.get("gender"),
        age=profile_data.get("age"),
        preferred_pronoun=profile_data.get("preferred_pronoun"),
        self_description=profile_data.get("self_description")
    )

@router.patch("/{player_id}/profile")
async def update_player_profile(player_id: str, update_data: ProfileUpdate):
    user = await get_player_by_id(player_id)
    if not user:
        raise HTTPException(status_code=404, detail="Player not found")
    try:
        success = await memory_repo.update_profile(player_id, {update_data.field: update_data.value})
        return {"success": success}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.get("/{player_id}/map-state", response_model=MapCommand)
async def get_map_state(player_id: str):
    # Returns the default map state; Dev B's MapAgent will update this dynamically
    return MapCommand(map_theme="normal", music_track="normal", effects=[])
