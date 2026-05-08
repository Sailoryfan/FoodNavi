"""购物清单路由"""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from database import get_db
from schemas import ApiResponse, ShoppingGenerateRequest, ShoppingItemUpdate
from services import shopping_service

router = APIRouter(prefix="/api/shopping", tags=["购物清单"])


@router.post("/generate", response_model=ApiResponse)
def generate_shopping(
    req: ShoppingGenerateRequest,
    user_id: int = Query(1),
    db: Session = Depends(get_db)
):
    """根据菜谱生成购物清单"""
    result = shopping_service.generate_from_recipes(
        db, user_id=user_id, recipe_ids=req.recipe_ids
    )
    if not result:
        return ApiResponse(code=404, message="未找到指定菜谱")
    return ApiResponse(data=result)


@router.get("/{list_id}", response_model=ApiResponse)
def get_shopping_list(list_id: int, db: Session = Depends(get_db)):
    """获取购物清单"""
    result = shopping_service.get_shopping_list(db, list_id)
    if not result:
        return ApiResponse(code=404, message="购物清单不存在")
    return ApiResponse(data=result)


@router.put("/{list_id}/items/{item_id}", response_model=ApiResponse)
def update_item(
    list_id: int,
    item_id: int,
    req: ShoppingItemUpdate,
    db: Session = Depends(get_db)
):
    """更新购物清单物品状态"""
    result = shopping_service.update_item_status(
        db, list_id, item_id, bought=req.bought
    )
    if not result:
        return ApiResponse(code=404, message="购物清单不存在")
    return ApiResponse(data=result)
