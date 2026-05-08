"""推荐服务 — 基于规则的推荐引擎"""
import random
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from sqlalchemy import func
from models import (Recipe, UserPreference, UserRecipePool,
                    DailyRecommendation, FridgeItem)
from utils.synonym_matcher import matcher


def get_daily_recommendation(db: Session, user_id: int = 1,
                              meal_type: str = "lunch", count: int = 3):
    """
    每日推荐：
    1. 加载用户偏好
    2. 排除过敏食材
    3. 人群适宜性过滤
    4. 7天去重
    5. 评分排序
    """
    # 1. 加载用户偏好
    pref = db.query(UserPreference).filter(UserPreference.user_id == user_id).first()
    allergies = pref.allergies if pref else []
    family_members = pref.family_members if pref else []
    taste_prefs = pref.taste_prefs if pref else []

    has_child = any(m.get("type") == "child" for m in family_members) if family_members else False
    has_elder = any(m.get("type") == "elder" for m in family_members) if family_members else False

    # 2. 基础查询：按餐次筛选
    query = db.query(Recipe).filter(Recipe.meal_type.like(f'%"{meal_type}"%'))

    all_recipes = query.all()

    # 3. 排除过敏食材
    filtered = []
    for r in all_recipes:
        if _has_allergen(r, allergies):
            continue
        # 4. 人群过滤
        if has_child and not r.suitable_children:
            continue
        if has_elder and not r.suitable_elder:
            continue
        filtered.append(r)

    # 5. 7天去重
    seven_days_ago = (datetime.now() - timedelta(days=7)).strftime("%Y-%m-%d")
    recent = db.query(DailyRecommendation).filter(
        DailyRecommendation.user_id == user_id,
        DailyRecommendation.date >= seven_days_ago
    ).all()
    recent_ids = set()
    for rec in recent:
        if rec.recipe_ids:
            recent_ids.update(rec.recipe_ids)

    filtered = [r for r in filtered if r.id not in recent_ids]

    if not filtered:
        # 如果过滤后没有候选，放宽去重限制
        filtered = [r for r in all_recipes if not _has_allergen(r, allergies)]

    # 6. 评分
    scored = []
    month = datetime.now().month
    for r in filtered:
        score = _score_recipe(r, taste_prefs, month)
        scored.append((r, score))

    # 按分数降序，加随机性
    scored.sort(key=lambda x: x[1], reverse=True)
    top_pool = scored[:count * 3] if len(scored) > count * 3 else scored
    selected = random.sample(top_pool, min(count, len(top_pool)))

    recipe_ids = [r.id for r, _ in selected]

    # 记录推荐
    today = datetime.now().strftime("%Y-%m-%d")
    rec = DailyRecommendation(
        user_id=user_id,
        date=today,
        meal_type=meal_type,
        recipe_ids=recipe_ids,
        accepted_ids=[],
        rejected_ids=[]
    )
    db.add(rec)
    db.commit()

    return {
        "date": today,
        "meal_type": meal_type,
        "recipes": [_recipe_brief(r) for r, _ in selected]
    }


def get_fridge_recommendation(db: Session, user_id: int = 1,
                               ingredients: list[str] = None, count: int = 5):
    """
    冰箱食材推荐：
    根据用户提供的食材，匹配菜谱，按匹配率排序
    """
    if not ingredients:
        # 尝试从冰箱获取
        fridge_items = db.query(FridgeItem).filter(
            FridgeItem.user_id == user_id
        ).all()
        ingredients = [item.ingredient_name for item in fridge_items]

    if not ingredients:
        return {"recipes": [], "message": "冰箱为空，请提供食材"}

    all_recipes = db.query(Recipe).all()
    results = []

    for r in all_recipes:
        match_info = matcher.find_recipes_by_ingredients(
            ingredients, r.ingredients or []
        )
        if match_info["match_rate"] > 0:
            results.append({
                "recipe": _recipe_brief(r),
                "matched": match_info["matched"],
                "missing": match_info["missing"],
                "match_rate": match_info["match_rate"]
            })

    # 按匹配率降序
    results.sort(key=lambda x: x["match_rate"], reverse=True)
    return {"recipes": results[:count]}


def process_feedback(db: Session, user_id: int, recipe_id: int,
                     feedback_type: str):
    """处理用户反馈"""
    pool = db.query(UserRecipePool).filter(
        UserRecipePool.user_id == user_id,
        UserRecipePool.recipe_id == recipe_id
    ).first()

    if not pool:
        pool = UserRecipePool(
            user_id=user_id,
            recipe_id=recipe_id,
            frequency=0,
            cook_count=0
        )
        db.add(pool)

    if feedback_type == "like":
        pool.feedback = "like"
    elif feedback_type == "dislike":
        pool.feedback = "dislike"
    elif feedback_type == "cook":
        pool.cook_count += 1
        pool.frequency += 1

    db.commit()
    return {"message": "反馈已记录", "recipe_id": recipe_id, "feedback": feedback_type}


def get_weekly_plan(db: Session, user_id: int = 1):
    """获取本周推荐计划（7天 x 3餐）"""
    today = datetime.now()
    plan = []
    for i in range(7):
        day = today + timedelta(days=i)
        date_str = day.strftime("%Y-%m-%d")
        day_plan = {"date": date_str, "meals": {}}
        for meal in ["breakfast", "lunch", "dinner"]:
            # 每餐推荐1个
            result = get_daily_recommendation(db, user_id, meal, count=1)
            if result.get("recipes"):
                day_plan["meals"][meal] = result["recipes"][0]
        plan.append(day_plan)
    return {"weekly_plan": plan}


def replace_meal(db: Session, user_id: int = 1, meal_type: str = "lunch"):
    """替换周计划中某餐的菜品，返回新的单个菜品"""
    result = get_daily_recommendation(db, user_id, meal_type, count=1)
    if result.get("recipes"):
        return {"meal_type": meal_type, "recipe": result["recipes"][0]}
    return {"meal_type": meal_type, "recipe": None, "message": "没有找到可替换的菜品"}


# ---- 内部辅助函数 ----

def _has_allergen(recipe: Recipe, allergies: list[str]) -> bool:
    """检查菜谱是否包含过敏食材"""
    if not allergies:
        return False
    ingredients = recipe.ingredients or []
    for ing in ingredients:
        ing_name = ing.get("name", "")
        for allergen in allergies:
            if matcher.match(ing_name, allergen):
                return True
    return False


def _score_recipe(recipe: Recipe, taste_prefs: list[str], month: int) -> float:
    """菜谱评分（0-100）"""
    score = 50.0

    # 时令加分
    seasonal_ingredients = _get_seasonal_keywords(month)
    ingredients_text = " ".join(
        ing.get("name", "") for ing in (recipe.ingredients or [])
    )
    for kw in seasonal_ingredients:
        if kw in ingredients_text:
            score += 5

    # 口味偏好加分
    desc = (recipe.description or "") + " " + (recipe.tips or "")
    for pref in taste_prefs:
        if pref in desc or pref in (recipe.name or ""):
            score += 8

    # 难度适中加分
    if recipe.difficulty and recipe.difficulty <= 3:
        score += 5

    # 烹饪时间适中加分
    if recipe.cook_time_min and 10 <= recipe.cook_time_min <= 45:
        score += 5

    # 随机波动
    score += random.uniform(-5, 5)

    return score


def _get_seasonal_keywords(month: int) -> list[str]:
    """获取当季食材关键词"""
    if month in (3, 4, 5):  # 春
        return ["春笋", "荠菜", "韭菜", "蚕豆", "豌豆"]
    elif month in (6, 7, 8):  # 夏
        return ["西瓜", "黄瓜", "番茄", "茄子", "毛豆", "丝瓜"]
    elif month in (9, 10, 11):  # 秋
        return ["南瓜", "莲藕", "山药", "板栗", "螃蟹"]
    else:  # 冬
        return ["白萝卜", "羊肉", "白菜", "豆腐", "牛肉"]


def _recipe_brief(recipe: Recipe) -> dict:
    """菜谱简要信息"""
    return {
        "id": recipe.id,
        "name": recipe.name,
        "description": recipe.description,
        "category": recipe.category,
        "difficulty": recipe.difficulty,
        "cook_time_min": recipe.cook_time_min,
        "spicy_level": recipe.spicy_level,
        "meal_type": recipe.meal_type,
        "suitable_children": recipe.suitable_children,
        "suitable_elder": recipe.suitable_elder,
    }
