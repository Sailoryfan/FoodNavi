"""食材同义词匹配器"""
import json
from config import SYNONYMS_JSON


class SynonymMatcher:
    """食材同义词匹配"""

    def __init__(self):
        self._synonyms: dict[str, list[str]] = {}
        self._canonical_map: dict[str, str] = {}  # 别名 -> 标准名
        self._load()

    def _load(self):
        """加载同义词数据"""
        try:
            with open(SYNONYMS_JSON, "r", encoding="utf-8") as f:
                self._synonyms = json.load(f)
        except FileNotFoundError:
            self._synonyms = {}

        # 构建反向映射：每个别名 -> 标准名（取该组第一个作为标准名）
        for canonical, variants in self._synonyms.items():
            all_names = [canonical] + variants
            for name in all_names:
                if name not in self._canonical_map:
                    self._canonical_map[name] = canonical

    def get_canonical(self, name: str) -> str:
        """获取食材的标准名"""
        return self._canonical_map.get(name, name)

    def get_all_variants(self, name: str) -> list[str]:
        """获取食材的所有同义词（包括自身）"""
        canonical = self.get_canonical(name)
        variants = self._synonyms.get(canonical, [])
        result = list(set([canonical] + variants))
        return result

    def match(self, name1: str, name2: str) -> bool:
        """判断两个食材名是否指同一食材"""
        return self.get_canonical(name1) == self.get_canonical(name2)

    def find_recipes_by_ingredients(self, user_ingredients: list[str],
                                     recipe_ingredients: list[dict]) -> dict:
        """
        检查用户食材与菜谱食材的匹配情况
        返回: {"matched": [...], "missing": [...], "match_rate": float}
        """
        user_set = set()
        for ing in user_ingredients:
            user_set.add(self.get_canonical(ing))
            user_set.update(self.get_all_variants(ing))

        matched = []
        missing = []
        for ing in recipe_ingredients:
            ing_name = ing.get("name", "")
            if not ing_name or ing_name in ("总量：", "每份：") or "需要确定" in ing_name:
                continue
            if self.get_canonical(ing_name) in user_set or ing_name in user_set:
                matched.append(ing_name)
            else:
                missing.append(ing_name)

        total = len(matched) + len(missing)
        match_rate = len(matched) / total if total > 0 else 0

        return {
            "matched": matched,
            "missing": missing,
            "match_rate": round(match_rate, 2)
        }


# 全局实例
matcher = SynonymMatcher()
