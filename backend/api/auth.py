# Placeholder — Dev C: POST /auth/signup, POST /auth/signin
from fastapi import APIRouter, HTTPException, status
from core.models import SignUpRequest, SignInRequest, PlayerProfile
from core.security import get_password_hash, verify_password
from db.player_repo import create_player, get_player_by_username
from agents.memory_repository import MockMemoryRepository

# Khởi tạo Memory Repo (tương lai sẽ dùng chung instance với MemoryAgent/Mem0)
memory_repo = MockMemoryRepository()

router = APIRouter()

@router.post("/signup")
async def signup(request: SignUpRequest):
    # Check if user exists
    existing = await get_player_by_username(request.username)
    if existing:
        raise HTTPException(status_code=400, detail="Username already registered")
        
    hashed_pwd = get_password_hash(request.password)
    try:
        user_id = await create_player(request.username, hashed_pwd)
        user = await get_player_by_username(request.username)
        player_id = str(user["player_id"])
        
        # Bưng tuổi và giới tính qua persistent memory
        await memory_repo.update_profile(player_id, {
            "age": request.age,
            "gender": request.gender
        })
        
        return {"user_id": user_id, "player_id": player_id}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/signin", response_model=PlayerProfile)
async def signin(request: SignInRequest):
    user = await get_player_by_username(request.username)
    if not user:
        raise HTTPException(status_code=401, detail="Invalid credentials")
        
    if not verify_password(request.password, user["password_hash"]):
        raise HTTPException(status_code=401, detail="Invalid credentials")
        
    player_id = str(user["player_id"])
    
    # Lấy thông tin profile từ persistent memory
    profile_data = await memory_repo.get_profile(player_id) or {}
        
    return PlayerProfile(
        player_id=player_id,
        user_id=user["user_id"],
        username=user["username"],
        gender=profile_data.get("gender"),
        age=profile_data.get("age"),
        preferred_pronoun=profile_data.get("preferred_pronoun"),
        self_description=profile_data.get("self_description")
    )
