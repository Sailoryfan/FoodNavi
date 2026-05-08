"""Pydantic 请求/响应模型"""
from typing import Any, Optional
from pydantic import BaseModel


# ---- 统一响应格式 ----
class ApiResponse(BaseModel):
    code: int = 0
    message: str = "success"
    data: Any = None


# ---- 菜谱 ----
class RecipeBrief(BaseModel):
    id: int
    name: str
    description: Optional[str] = None
    category: Optional[str] = None
    difficulty: Optional[int] = None
    cook_time_min: Optional[int] = None
    spicy_level: Optional[int] = None
    meal_type: Optional[list] = None
    suitable_children: Optional[bool] = None
    suitable_elder: Optional[bool] = None

    class Config:
        from_attributes = True


class RecipeDetail(BaseModel):
    id: int
    name: str
    description: Optional[str] = None
    category: Optional[str] = None
    dish_type: Optional[str] = None
    difficulty: Optional[int] = None
    cook_time_min: Optional[int] = None
    spicy_level: Optional[int] = None
    meal_type: Optional[list] = None
    suitable_children: Optional[bool] = None
    suitable_elder: Optional[bool] = None
    default_servings: Optional[int] = None
    ingredients: Optional[list] = None
    steps: Optional[list] = None
    tips: Optional[str] = None
    source: Optional[str] = None

    class Config:
        from_attributes = True


# ---- 推荐 ----
class FridgeRecommendRequest(BaseModel):
    ingredients: list[str]


class FeedbackRequest(BaseModel):
    recipe_id: int
    feedback_type: str  # "like", "dislike", "cook"


# ---- 购物清单 ----
class ShoppingGenerateRequest(BaseModel):
    recipe_ids: list[int]


class ShoppingItemUpdate(BaseModel):
    bought: bool = True


# ---- 冰箱 ----
class FridgeAddRequest(BaseModel):
    ingredient_name: str
    amount: float = 0
    unit: str = "份"
    purchase_date: Optional[str] = None
    expiry_date: Optional[str] = None


# ---- 用户偏好 ----
class UserPreferenceUpdate(BaseModel):
    family_size: Optional[int] = None
    taste_prefs: Optional[list[str]] = None
    allergies: Optional[list[str]] = None
    family_members: Optional[list[dict]] = None
