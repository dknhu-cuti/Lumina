# Placeholder — Dev C: GET /centers, POST /player/{id}/referral
from fastapi import APIRouter, HTTPException
from typing import List
from core.models import CenterInfo, ReferralLog
from db.referral_repo import log_referral as db_log_referral

router = APIRouter()

@router.get("/centers", response_model=List[CenterInfo])
async def get_centers():
    return [
        CenterInfo(name="Tổng đài Tư vấn Sức khỏe Tâm thần", contact="1800 599 100"),
        CenterInfo(name="Đường dây nóng Hỗ trợ Tâm lý", contact="1900 0027"),
        CenterInfo(name="Trung tâm Tư vấn Tâm lý TP.HCM", contact="(028) 3829 6904"),
    ]

@router.post("/player/{player_id}/referral")
async def log_referral_endpoint(player_id: str, referral: ReferralLog):
    try:
        for center in referral.suggested_centers:
            await db_log_referral(
                player_id=player_id,
                trigger_reason=referral.trigger_reason,
                player_accepted=referral.stabilized,
                center_name=center.name,
                center_contact=center.contact
            )
        return {"success": True}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
