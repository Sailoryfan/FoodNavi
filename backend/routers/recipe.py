"""菜谱相关路由"""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from database import get_db
from models import Recipe, TimeFeedback
from schemas import ApiResponse
from services import recipe_service, nutrition_service

router = APIRouter(prefix="/api/recipes", tags=["菜谱"])


@router.get("", response_model=ApiResponse)
def list_recipes(
    category: str = None,
    difficulty: int = None,
    spicy_level: int = None,
    meal_type: str = None,
    time_category: str = None,
    keyword: str = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db)
):
    """获取菜谱列表（支持筛选和分页）"""
    result = recipe_service.get_recipes(
        db, category=category, difficulty=difficulty,
        spicy_level=spicy_level, meal_type=meal_type,
        time_category=time_category,
        keyword=keyword, page=page, page_size=page_size
    )
    return ApiResponse(data=result)


@router.get("/search", response_model=ApiResponse)
def search_recipes(
    q: str = Query(..., min_length=1),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db)
):
    """搜索菜谱"""
    result = recipe_service.search_recipes(db, q, page=page, page_size=page_size)
    return ApiResponse(data=result)


@router.get("/random", response_model=ApiResponse)
def random_recipe(db: Session = Depends(get_db)):
    """随机获取一个菜谱"""
    result = recipe_service.random_recipe(db)
    if not result:
        return ApiResponse(code=404, message="没有菜谱数据")
    return ApiResponse(data=result)


@router.get("/{recipe_id}/nutrition", response_model=ApiResponse)
def get_nutrition(recipe_id: int, db: Session = Depends(get_db)):
    """获取菜谱营养估算"""
    result = nutrition_service.get_recipe_nutrition(db, recipe_id)
    if not result:
        return ApiResponse(code=404, message="菜谱不存在")
    return ApiResponse(data=result)


@router.get("/{recipe_id}", response_model=ApiResponse)
def get_recipe(recipe_id: int, db: Session = Depends(get_db)):
    """获取菜谱详情"""
    result = recipe_service.get_recipe(db, recipe_id)
    if not result:
        return ApiResponse(code=404, message="菜谱不存在")
    return ApiResponse(data=result)


@router.post("/{recipe_id}/time-feedback", response_model=ApiResponse)
def submit_time_feedback(recipe_id: int, suggested_time: int = Query(..., ge=5, le=300), db: Session = Depends(get_db)):
    """Submit time correction feedback"""
    # Verify recipe exists
    recipe = db.query(Recipe).filter(Recipe.id == recipe_id).first()
    if not recipe:
        return ApiResponse(code=404, message="菜谱不存在")

    # Save feedback
    feedback = TimeFeedback(recipe_id=recipe_id, suggested_time=suggested_time)
    db.add(feedback)
    db.commit()

    # If 3+ feedbacks, update cook_time_min to median
    feedbacks = db.query(TimeFeedback).filter(TimeFeedback.recipe_id == recipe_id).all()
    if len(feedbacks) >= 3:
        times = sorted([f.suggested_time for f in feedbacks])
        median = times[len(times) // 2]
        recipe.cook_time_min = median
        db.commit()

    return ApiResponse(message="感谢反馈！")
