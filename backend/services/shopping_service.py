"""购物清单服务"""
from datetime import datetime
from sqlalchemy.orm import Session
from models import ShoppingList, Recipe, FridgeItem
from utils.synonym_matcher import matcher


def generate_from_recipes(db: Session, user_id: int, recipe_ids: list[int]):
    """
    根据菜谱生成购物清单：
    1. 合并所有食材
    2. 检查冰箱现有食材
    3. 按类别分组
    """
    # 获取菜谱
    recipes = db.query(Recipe).filter(Recipe.id.in_(recipe_ids)).all()
    if not recipes:
        return None

    # 合并食材
    merged = {}  # key: canonical_name -> {name, amount, unit, category}
    for r in recipes:
        for ing in (r.ingredients or []):
            name = ing.get("name", "")
            if not name or "总量" in name or "每份" in name or "需要确定" in name:
                continue
            canonical = matcher.get_canonical(name)
            if canonical in merged:
                merged[canonical]["amount"] = (merged[canonical]["amount"] or 0) + (ing.get("amount") or 0)
            else:
                merged[canonical] = {
                    "name": name,
                    "amount": ing.get("amount"),
                    "unit": ing.get("unit", ""),
                    "category": ing.get("category", "其他"),
                    "bought": False
                }

    # 检查冰箱
    fridge_items = db.query(FridgeItem).filter(
        FridgeItem.user_id == user_id
    ).all()
    fridge_names = [item.ingredient_name for item in fridge_items]

    items = []
    for name, info in merged.items():
        in_fridge = any(
            matcher.match(name, fn) for fn in fridge_names
        )
        item = {
            **info,
            "in_fridge": in_fridge
        }
        items.append(item)

    # 按类别分组
    items.sort(key=lambda x: x.get("category", ""))

    # 保存购物清单
    today = datetime.now().strftime("%Y-%m-%d")
    shopping = ShoppingList(
        user_id=user_id,
        date=today,
        items=items,
        recipe_ids=recipe_ids,
        status="active"
    )
    db.add(shopping)
    db.commit()
    db.refresh(shopping)

    return {
        "id": shopping.id,
        "date": today,
        "items": items,
        "recipe_ids": recipe_ids,
        "status": "active",
        "total_items": len(items),
        "in_fridge_count": sum(1 for i in items if i.get("in_fridge"))
    }


def get_shopping_list(db: Session, list_id: int):
    """获取购物清单"""
    sl = db.query(ShoppingList).filter(ShoppingList.id == list_id).first()
    if not sl:
        return None
    return {
        "id": sl.id,
        "date": sl.date,
        "items": sl.items,
        "recipe_ids": sl.recipe_ids,
        "status": sl.status
    }


def update_item_status(db: Session, list_id: int, item_index: int,
                       bought: bool = True):
    """更新购物清单中某个物品的购买状态"""
    sl = db.query(ShoppingList).filter(ShoppingList.id == list_id).first()
    if not sl:
        return None

    items = sl.items or []
    if 0 <= item_index < len(items):
        items[item_index]["bought"] = bought
        sl.items = items

    # 检查是否全部购买
    if all(item.get("bought") for item in items):
        sl.status = "completed"

    db.commit()
    return {
        "id": sl.id,
        "items": sl.items,
        "status": sl.status
    }
