"""冰箱管理路由"""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from database import get_db
from schemas import ApiResponse, FridgeAddRequest
from services import fridge_service

router = APIRouter(prefix="/api/fridge", tags=["冰箱"])


@router.post("/add", response_model=ApiResponse)
def add_ingredient(
    req: FridgeAddRequest,
    user_id: int = Query(1),
    db: Session = Depends(get_db)
):
    """添加食材到冰箱"""
    result = fridge_service.add_ingredient(
        db, user_id=user_id,
        ingredient_name=req.ingredient_name,
        amount=req.amount, unit=req.unit,
        purchase_date=req.purchase_date,
        expiry_date=req.expiry_date
    )
    return ApiResponse(data=result)


@router.delete("/{item_id}", response_model=ApiResponse)
def remove_ingredient(item_id: int, db: Session = Depends(get_db)):
    """从冰箱移除食材"""
    success = fridge_service.remove_ingredient(db, item_id)
    if not success:
        return ApiResponse(code=404, message="食材不存在")
    return ApiResponse(message="已移除")


@router.get("", response_model=ApiResponse)
def get_contents(
    user_id: int = Query(1),
    db: Session = Depends(get_db)
):
    """获取冰箱内容"""
    result = fridge_service.get_contents(db, user_id=user_id)
    return ApiResponse(data=result)


@router.get("/expiring", response_model=ApiResponse)
def get_expiring(
    user_id: int = Query(1),
    days: int = Query(3, ge=1, le=30),
    db: Session = Depends(get_db)
):
    """获取即将过期的食材"""
    result = fridge_service.get_expiring(db, user_id=user_id, days=days)
    return ApiResponse(data=result)
