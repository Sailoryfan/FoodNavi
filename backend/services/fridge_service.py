"""冰箱管理服务"""
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from models import FridgeItem


def add_ingredient(db: Session, user_id: int, ingredient_name: str,
                   amount: float = 0, unit: str = "份",
                   purchase_date: str = None, expiry_date: str = None):
    """添加食材到冰箱"""
    if not purchase_date:
        purchase_date = datetime.now().strftime("%Y-%m-%d")
    if not expiry_date:
        # 默认7天保质期
        expiry_date = (datetime.now() + timedelta(days=7)).strftime("%Y-%m-%d")

    item = FridgeItem(
        user_id=user_id,
        ingredient_name=ingredient_name,
        amount=amount,
        unit=unit,
        purchase_date=purchase_date,
        expiry_date=expiry_date
    )
    db.add(item)
    db.commit()
    db.refresh(item)
    return _item_to_dict(item)


def remove_ingredient(db: Session, item_id: int):
    """从冰箱移除食材"""
    item = db.query(FridgeItem).filter(FridgeItem.id == item_id).first()
    if not item:
        return False
    db.delete(item)
    db.commit()
    return True


def get_contents(db: Session, user_id: int = 1):
    """获取冰箱内容"""
    items = db.query(FridgeItem).filter(
        FridgeItem.user_id == user_id
    ).all()
    return [_item_to_dict(item) for item in items]


def get_expiring(db: Session, user_id: int = 1, days: int = 3):
    """获取即将过期的食材（默认3天内）"""
    deadline = (datetime.now() + timedelta(days=days)).strftime("%Y-%m-%d")
    today = datetime.now().strftime("%Y-%m-%d")
    items = db.query(FridgeItem).filter(
        FridgeItem.user_id == user_id,
        FridgeItem.expiry_date <= deadline,
        FridgeItem.expiry_date >= today
    ).all()
    return [_item_to_dict(item) for item in items]


def _item_to_dict(item: FridgeItem) -> dict:
    return {
        "id": item.id,
        "ingredient_name": item.ingredient_name,
        "amount": item.amount,
        "unit": item.unit,
        "purchase_date": item.purchase_date,
        "expiry_date": item.expiry_date
    }
