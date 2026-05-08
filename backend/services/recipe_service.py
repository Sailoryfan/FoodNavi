"""菜谱服务"""
import random
from sqlalchemy.orm import Session
from sqlalchemy import or_
from models import Recipe
from utils.synonym_matcher import matcher


def get_recipes(db: Session, category: str = None, difficulty: int = None,
                spicy_level: int = None, meal_type: str = None,
                time_category: str = None,
                keyword: str = None, page: int = 1, page_size: int = 20):
    """获取菜谱列表（带筛选和分页）"""
    query = db.query(Recipe)

    # 分类筛选
    if category:
        query = query.filter(Recipe.category == category)

    # 难度筛选
    if difficulty is not None:
        query = query.filter(Recipe.difficulty == difficulty)

    # 辣度筛选
    if spicy_level is not None:
        query = query.filter(Recipe.spicy_level == spicy_level)

    # 时间分类筛选
    if time_category:
        if time_category == "fast":
            query = query.filter(Recipe.cook_time_min <= 15)
        elif time_category == "normal":
            query = query.filter(Recipe.cook_time_min > 15, Recipe.cook_time_min <= 30)
        elif time_category == "slow":
            query = query.filter(Recipe.cook_time_min > 30, Recipe.cook_time_min <= 60)
        elif time_category == "elaborate":
            query = query.filter(Recipe.cook_time_min > 60)

    # 餐次筛选
    if meal_type:
        # SQLite JSON 字段用 LIKE 模糊匹配
        query = query.filter(Recipe.meal_type.like(f'%"{meal_type}"%'))

    # 关键词搜索（名称 + 描述 + 食材，支持同义词）
    if keyword:
        # 先用同义词扩展关键词
        all_variants = matcher.get_all_variants(keyword)
        conditions = []
        for variant in all_variants:
            conditions.append(Recipe.name.like(f"%{variant}%"))
            conditions.append(Recipe.description.like(f"%{variant}%"))
            conditions.append(Recipe.ingredients.like(f"%{variant}%"))
        query = query.filter(or_(*conditions))

    # 总数
    total = query.count()

    # 分页
    recipes = query.offset((page - 1) * page_size).limit(page_size).all()

    return {
        "total": total,
        "page": page,
        "page_size": page_size,
        "recipes": [_recipe_to_dict(r) for r in recipes]
    }


def get_recipe(db: Session, recipe_id: int):
    """获取菜谱详情"""
    recipe = db.query(Recipe).filter(Recipe.id == recipe_id).first()
    if not recipe:
        return None
    return _recipe_to_dict(recipe)


def random_recipe(db: Session):
    """随机获取一个菜谱"""
    count = db.query(Recipe).count()
    if count == 0:
        return None
    offset = random.randint(0, count - 1)
    recipe = db.query(Recipe).offset(offset).limit(1).first()
    return _recipe_to_dict(recipe)


def search_recipes(db: Session, q: str, page: int = 1, page_size: int = 20):
    """搜索菜谱"""
    return get_recipes(db, keyword=q, page=page, page_size=page_size)


def _recipe_to_dict(recipe: Recipe) -> dict:
    """将 Recipe 对象转为字典"""
    return {
        "id": recipe.id,
        "name": recipe.name,
        "description": recipe.description,
        "category": recipe.category,
        "dish_type": recipe.dish_type,
        "difficulty": recipe.difficulty,
        "cook_time_min": recipe.cook_time_min,
        "spicy_level": recipe.spicy_level,
        "meal_type": recipe.meal_type,
        "suitable_children": recipe.suitable_children,
        "suitable_elder": recipe.suitable_elder,
        "default_servings": recipe.default_servings,
        "ingredients": recipe.ingredients,
        "steps": recipe.steps,
        "tips": recipe.tips,
        "source": recipe.source,
    }
