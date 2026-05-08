"""SQLAlchemy 数据库模型"""
from datetime import datetime
from sqlalchemy import Column, Integer, String, Float, Boolean, Text, DateTime, JSON
from sqlalchemy.sql import func
from database import Base


class Recipe(Base):
    """菜谱表"""
    __tablename__ = "recipes"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False, index=True)
    description = Column(Text)
    category = Column(String(50), index=True)
    dish_type = Column(String(50))
    difficulty = Column(Integer, default=1)  # 1-5
    cook_time_min = Column(Integer, default=0)
    spicy_level = Column(Integer, default=0)  # 0-3
    meal_type = Column(JSON)  # ["lunch", "dinner", "breakfast"]
    suitable_children = Column(Boolean, default=True)
    suitable_elder = Column(Boolean, default=True)
    default_servings = Column(Integer, default=2)
    ingredients = Column(JSON)  # [{"name": ..., "amount": ..., "unit": ...}]
    steps = Column(JSON)  # [{"step": 1, "desc": "..."}]
    tips = Column(Text)
    source = Column(String(50))
    source_path = Column(String(200))
    created_at = Column(DateTime, server_default=func.now())


class Ingredient(Base):
    """食材统计表"""
    __tablename__ = "ingredients"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False, unique=True, index=True)
    category = Column(String(50))
    count = Column(Integer, default=0)
    recipes = Column(JSON)  # ["菜谱名1", "菜谱名2"]


class Synonym(Base):
    """食材同义词表"""
    __tablename__ = "synonyms"

    id = Column(Integer, primary_key=True, index=True)
    canonical = Column(String(100), nullable=False, unique=True, index=True)
    variants = Column(JSON)  # ["别名1", "别名2"]


class UserPreference(Base):
    """用户偏好表"""
    __tablename__ = "user_preferences"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, default=1, index=True)
    family_size = Column(Integer, default=2)
    taste_prefs = Column(JSON)  # ["咸鲜", "酸甜", "清淡"]
    allergies = Column(JSON)  # ["花生", "海鲜"]
    family_members = Column(JSON)  # [{"name": "...", "age": 30, "type": "adult"}]


class UserRecipePool(Base):
    """用户菜谱池（收藏/历史）"""
    __tablename__ = "user_recipe_pool"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, default=1, index=True)
    recipe_id = Column(Integer, nullable=False, index=True)
    frequency = Column(Integer, default=0)
    cook_count = Column(Integer, default=0)
    feedback = Column(String(20))  # "like", "dislike", null


class DailyRecommendation(Base):
    """每日推荐记录"""
    __tablename__ = "daily_recommendations"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, default=1, index=True)
    date = Column(String(10), nullable=False)  # "2026-05-08"
    meal_type = Column(String(20))  # "lunch", "dinner"
    recipe_ids = Column(JSON)  # [1, 2, 3]
    accepted_ids = Column(JSON)  # [1]
    rejected_ids = Column(JSON)  # [2]


class ShoppingList(Base):
    """购物清单"""
    __tablename__ = "shopping_lists"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, default=1, index=True)
    date = Column(String(10))
    items = Column(JSON)  # [{"name": ..., "amount": ..., "unit": ..., "category": ..., "bought": false}]
    recipe_ids = Column(JSON)  # [1, 2, 3]
    status = Column(String(20), default="active")  # "active", "completed"


class FridgeItem(Base):
    """冰箱食材"""
    __tablename__ = "fridge_items"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, default=1, index=True)
    ingredient_name = Column(String(100), nullable=False)
    amount = Column(Float, default=0)
    unit = Column(String(20))
    purchase_date = Column(String(10))  # "2026-05-08"
    expiry_date = Column(String(10))  # "2026-05-15"


class TimeFeedback(Base):
    """时间反馈表"""
    __tablename__ = "time_feedbacks"

    id = Column(Integer, primary_key=True, autoincrement=True)
    recipe_id = Column(Integer, nullable=False)
    suggested_time = Column(Integer, nullable=False)  # minutes
    created_at = Column(DateTime, default=datetime.utcnow)
