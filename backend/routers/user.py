"""用户偏好路由"""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from database import get_db
from models import UserPreference
from schemas import ApiResponse, UserPreferenceUpdate

router = APIRouter(prefix="/api/user", tags=["用户"])


@router.get("/preferences", response_model=ApiResponse)
def get_preferences(
    user_id: int = Query(1),
    db: Session = Depends(get_db)
):
    """获取用户偏好"""
    pref = db.query(UserPreference).filter(
        UserPreference.user_id == user_id
    ).first()
    if not pref:
        return ApiResponse(code=404, message="未找到用户偏好")
    return ApiResponse(data={
        "user_id": pref.user_id,
        "family_size": pref.family_size,
        "taste_prefs": pref.taste_prefs,
        "allergies": pref.allergies,
        "family_members": pref.family_members
    })


@router.put("/preferences", response_model=ApiResponse)
def update_preferences(
    req: UserPreferenceUpdate,
    user_id: int = Query(1),
    db: Session = Depends(get_db)
):
    """更新用户偏好"""
    pref = db.query(UserPreference).filter(
        UserPreference.user_id == user_id
    ).first()
    if not pref:
        pref = UserPreference(user_id=user_id)
        db.add(pref)

    if req.family_size is not None:
        pref.family_size = req.family_size
    if req.taste_prefs is not None:
        pref.taste_prefs = req.taste_prefs
    if req.allergies is not None:
        pref.allergies = req.allergies
    if req.family_members is not None:
        pref.family_members = req.family_members

    db.commit()
    db.refresh(pref)

    return ApiResponse(data={
        "user_id": pref.user_id,
        "family_size": pref.family_size,
        "taste_prefs": pref.taste_prefs,
        "allergies": pref.allergies,
        "family_members": pref.family_members
    })
