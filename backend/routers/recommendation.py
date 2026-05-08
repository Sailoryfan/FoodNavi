"""推荐相关路由"""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from database import get_db
from schemas import ApiResponse, FridgeRecommendRequest, FeedbackRequest
from services import recommendation_service, shopping_service

router = APIRouter(prefix="/api/recommend", tags=["推荐"])


@router.get("/daily", response_model=ApiResponse)
def daily_recommendation(
    meal_type: str = Query("lunch", description="餐次: breakfast/lunch/dinner"),
    count: int = Query(3, ge=1, le=10),
    user_id: int = Query(1),
    db: Session = Depends(get_db)
):
    """每日推荐"""
    result = recommendation_service.get_daily_recommendation(
        db, user_id=user_id, meal_type=meal_type, count=count
    )
    return ApiResponse(data=result)


@router.post("/fridge", response_model=ApiResponse)
def fridge_recommendation(
    req: FridgeRecommendRequest,
    user_id: int = Query(1),
    count: int = Query(5, ge=1, le=20),
    db: Session = Depends(get_db)
):
    """冰箱食材推荐"""
    result = recommendation_service.get_fridge_recommendation(
        db, user_id=user_id, ingredients=req.ingredients, count=count
    )
    return ApiResponse(data=result)


@router.post("/feedback", response_model=ApiResponse)
def feedback(
    req: FeedbackRequest,
    user_id: int = Query(1),
    db: Session = Depends(get_db)
):
    """用户反馈"""
    result = recommendation_service.process_feedback(
        db, user_id=user_id, recipe_id=req.recipe_id,
        feedback_type=req.feedback_type
    )
    return ApiResponse(data=result)


@router.get("/weekly", response_model=ApiResponse)
def weekly_plan(
    user_id: int = Query(1),
    db: Session = Depends(get_db)
):
    """每周推荐计划"""
    result = recommendation_service.get_weekly_plan(db, user_id=user_id)
    return ApiResponse(data=result)


@router.post("/weekly/replace", response_model=ApiResponse)
def replace_weekly_meal(
    user_id: int = Query(1),
    meal_type: str = Query(..., description="餐次: breakfast/lunch/dinner"),
    db: Session = Depends(get_db)
):
    """替换周计划中某餐的菜品"""
    result = recommendation_service.replace_meal(db, user_id=user_id, meal_type=meal_type)
    return ApiResponse(data=result)


@router.post("/weekly/shopping", response_model=ApiResponse)
def weekly_shopping(
    user_id: int = Query(1),
    db: Session = Depends(get_db)
):
    """从当前周计划生成采购清单"""
    # 获取周计划
    plan_data = recommendation_service.get_weekly_plan(db, user_id=user_id)
    recipe_ids = []
    for day in plan_data.get("weekly_plan", []):
        for meal_key, meal_data in day.get("meals", {}).items():
            if isinstance(meal_data, dict) and meal_data.get("id"):
                recipe_ids.append(meal_data["id"])
    if not recipe_ids:
        return ApiResponse(code=400, message="周计划为空，无法生成采购清单")
    result = shopping_service.generate_from_recipes(db, user_id=user_id, recipe_ids=recipe_ids)
    return ApiResponse(data=result)
