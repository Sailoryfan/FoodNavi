"""数据库初始化 — 从 JSON 文件导入数据"""
import json
from sqlalchemy.orm import Session
from models import Recipe, Ingredient, Synonym, UserPreference
from config import RECIPES_JSON, INGREDIENTS_JSON, SYNONYMS_JSON


def init_db(db: Session):
    """初始化数据库：导入菜谱、食材、同义词数据"""
    # 检查是否已有数据
    if db.query(Recipe).count() > 0:
        print("数据库已有数据，跳过初始化")
        return

    print("开始初始化数据库...")

    # 导入菜谱
    _import_recipes(db)

    # Fix unreasonable cook times
    fixed = db.query(Recipe).filter(Recipe.cook_time_min < 5).update({Recipe.cook_time_min: 15})
    if fixed:
        db.commit()
    # 导入食材统计
    _import_ingredients(db)
    # 导入同义词
    _import_synonyms(db)
    # 创建默认用户偏好
    _create_default_preference(db)

    print("数据库初始化完成！")


def _import_recipes(db: Session):
    """导入菜谱数据"""
    try:
        with open(RECIPES_JSON, "r", encoding="utf-8") as f:
            recipes = json.load(f)
    except FileNotFoundError:
        print(f"警告：未找到 {RECIPES_JSON}")
        return

    count = 0
    for r in recipes:
        recipe = Recipe(
            name=r.get("name", ""),
            description=r.get("description", ""),
            category=r.get("category", ""),
            dish_type=r.get("dish_type", ""),
            difficulty=r.get("difficulty", 1),
            cook_time_min=r.get("cook_time_min", 0),
            spicy_level=r.get("spicy_level", 0),
            meal_type=r.get("meal_type", []),
            suitable_children=r.get("suitable_children", True),
            suitable_elder=r.get("suitable_elder", True),
            default_servings=r.get("default_servings", 2),
            ingredients=r.get("ingredients", []),
            steps=r.get("steps", []),
            tips=r.get("tips", ""),
            source=r.get("source", ""),
            source_path=r.get("source_path", ""),
        )
        db.add(recipe)
        count += 1

    db.commit()
    print(f"已导入 {count} 条菜谱")


def _import_ingredients(db: Session):
    """导入食材统计数据"""
    try:
        with open(INGREDIENTS_JSON, "r", encoding="utf-8") as f:
            ingredients = json.load(f)
    except FileNotFoundError:
        print(f"警告：未找到 {INGREDIENTS_JSON}")
        return

    count = 0
    for ing in ingredients:
        name = ing.get("name", "")
        if not name or "每份" in name or "总量" in name:
            continue
        ingredient = Ingredient(
            name=name,
            category=ing.get("category", "其他"),
            count=ing.get("count", 0),
            recipes=ing.get("recipes", [])
        )
        db.add(ingredient)
        count += 1

    db.commit()
    print(f"已导入 {count} 条食材统计")


def _import_synonyms(db: Session):
    """导入同义词数据"""
    try:
        with open(SYNONYMS_JSON, "r", encoding="utf-8") as f:
            synonyms = json.load(f)
    except FileNotFoundError:
        print(f"警告：未找到 {SYNONYMS_JSON}")
        return

    # synonyms.json 格式: {"番茄": ["西红柿", "洋柿子"], "西红柿": ["番茄", "洋柿子"], ...}
    # 需要去重，只保留标准名 -> 别名列表
    canonical_set = set()
    count = 0
    for canonical, variants in synonyms.items():
        if canonical in canonical_set:
            continue
        # 标记该组所有名称为已处理
        canonical_set.add(canonical)
        canonical_set.update(variants)

        synonym = Synonym(
            canonical=canonical,
            variants=variants
        )
        db.add(synonym)
        count += 1

    db.commit()
    print(f"已导入 {count} 组同义词")


def _create_default_preference(db: Session):
    """创建默认用户偏好"""
    if db.query(UserPreference).count() > 0:
        return

    pref = UserPreference(
        user_id=1,
        family_size=2,
        taste_prefs=["家常", "清淡"],
        allergies=[],
        family_members=[
            {"name": "用户", "age": 30, "type": "adult"}
        ]
    )
    db.add(pref)
    db.commit()
    print("已创建默认用户偏好")
