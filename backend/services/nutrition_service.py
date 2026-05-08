"""营养估算服务 — 基于食材分类的粗略营养参考"""
from sqlalchemy.orm import Session
from models import Recipe

# 每 100g 食材分类的典型营养范围（估算值，参考《中国食物成分表》）
CATEGORY_NUTRITION = {
    "蔬菜": {"calories": 25, "protein": 1.5, "fat": 0.3, "carbs": 5},
    "肉类": {"calories": 200, "protein": 18, "fat": 14, "carbs": 1},
    "海鲜": {"calories": 100, "protein": 18, "fat": 3, "carbs": 1},
    "蛋奶豆": {"calories": 140, "protein": 12, "fat": 9, "carbs": 4},
    "主食": {"calories": 350, "protein": 8, "fat": 1, "carbs": 75},
    "调味料": {"calories": 50, "protein": 1, "fat": 2, "carbs": 8},
    "水果坚果": {"calories": 80, "protein": 2, "fat": 5, "carbs": 12},
    "其他": {"calories": 50, "protein": 2, "fat": 2, "carbs": 8},
}

# 每道菜默认总重量估算（g），根据菜品类型
DISH_WEIGHT = {
    "荤菜": 400,
    "素菜": 300,
    "汤羹": 500,
    "主食": 350,
    "海鲜水产": 350,
    "甜品": 200,
    "饮品": 300,
    "早餐": 300,
    "半成品": 300,
    "调味料": 100,
    "其他": 350,
}


def estimate_nutrition(recipe: Recipe) -> dict:
    """根据食材分类估算菜谱营养值"""
    ingredients = recipe.ingredients or []
    category = recipe.category or "其他"
    total_weight = DISH_WEIGHT.get(category, 350)

    # 统计各分类食材的权重
    category_weights = {}
    total_amount = 0
    for ing in ingredients:
        cat = ing.get("category", "其他")
        amount_g = ing.get("amount_g", 0)
        if amount_g > 0:
            category_weights[cat] = category_weights.get(cat, 0) + amount_g
            total_amount += amount_g

    # 如果没有有效的克重数据，按均等权重分配
    if total_amount == 0:
        cats = list(set(ing.get("category", "其他") for ing in ingredients))
        if not cats:
            cats = ["其他"]
        weight_per_cat = total_weight / len(cats)
        category_weights = {cat: weight_per_cat for cat in cats}
        total_amount = total_weight

    # 计算加权营养值
    calories = 0
    protein = 0
    fat = 0
    carbs = 0

    for cat, weight in category_weights.items():
        ratio = weight / total_amount
        nutr = CATEGORY_NUTRITION.get(cat, CATEGORY_NUTRITION["其他"])
        # 按实际总重量和分类比例计算
        cat_weight_in_dish = total_weight * ratio
        calories += nutr["calories"] * cat_weight_in_dish / 100
        protein += nutr["protein"] * cat_weight_in_dish / 100
        fat += nutr["fat"] * cat_weight_in_dish / 100
        carbs += nutr["carbs"] * cat_weight_in_dish / 100

    return {
        "calories_kcal": round(calories),
        "protein_g": round(protein, 1),
        "fat_g": round(fat, 1),
        "carbs_g": round(carbs, 1),
        "note": "基于食材分类估算，仅供参考",
    }


def get_recipe_nutrition(db: Session, recipe_id: int) -> dict | None:
    """获取菜谱营养估算"""
    recipe = db.query(Recipe).filter(Recipe.id == recipe_id).first()
    if not recipe:
        return None
    nutrition = estimate_nutrition(recipe)
    nutrition["recipe_id"] = recipe_id
    nutrition["recipe_name"] = recipe.name
    return nutrition
