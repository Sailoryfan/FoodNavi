#!/usr/bin/env python3
"""Parse HowToCook Markdown recipes into structured JSON for 知食方舟."""
import os
import re
import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DISHES_DIR = BASE_DIR / "data" / "HowToCook" / "dishes"
OUTPUT_DIR = BASE_DIR / "backend" / "data"

# Category mapping from directory names
CATEGORY_MAP = {
    "aquatic": {"dish_type": "海鲜水产", "default_meal": "lunch"},
    "breakfast": {"dish_type": "早餐", "default_meal": "breakfast"},
    "condiment": {"dish_type": "调味料", "default_meal": "condiment"},
    "dessert": {"dish_type": "甜品", "default_meal": "snack"},
    "drink": {"dish_type": "饮品", "default_meal": "snack"},
    "meat_dish": {"dish_type": "荤菜", "default_meal": "lunch"},
    "semi-finished": {"dish_type": "半成品", "default_meal": "lunch"},
    "soup": {"dish_type": "汤羹", "default_meal": "dinner"},
    "staple": {"dish_type": "主食", "default_meal": "lunch"},
    "vegetable_dish": {"dish_type": "素菜", "default_meal": "lunch"},
}

# Spicy ingredient keywords
SPICY_KEYWORDS = ["辣椒", "花椒", "干辣椒", "小米辣", "朝天椒", "辣椒粉", "辣椒油",
                  "辣椒酱", "豆瓣酱", "辣", "芥末", "胡椒", "黑胡椒", "白胡椒"]

# Children unsuitable keywords
CHILDREN_EXCLUDE = ["酒", "白酒", "料酒", "啤酒", "黄酒", "咖啡"]

# Ingredient categories
INGREDIENT_CATEGORIES = {
    "蔬菜": ["白菜", "菠菜", "生菜", "油麦菜", "西兰花", "花菜", "茄子", "黄瓜", "番茄",
             "西红柿", "土豆", "胡萝卜", "萝卜", "青椒", "辣椒", "洋葱", "大蒜", "生姜",
             "姜", "蒜", "葱", "小葱", "大葱", "香葱", "韭菜", "芹菜", "豆芽", "莴笋",
             "南瓜", "冬瓜", "丝瓜", "苦瓜", "莲藕", "山药", "玉米", "毛豆", "豌豆",
             "四季豆", "豇豆", "豆角", "蘑菇", "香菇", "金针菇", "杏鲍菇", "木耳",
             "娃娃菜", "包菜", "卷心菜", "紫甘蓝", "空心菜", "苋菜", "茼蒿", "荠菜"],
    "肉类": ["猪肉", "牛肉", "羊肉", "鸡肉", "鸭肉", "鸡翅", "鸡腿", "鸡胸肉", "排骨",
             "五花肉", "里脊", "肉末", "肉丝", "肉片", "猪蹄", "猪排", "牛排", "腊肉",
             "火腿", "香肠", "培根", "鸡爪", "鸡胗", "鸭血"],
    "海鲜": ["鱼", "虾", "蟹", "贝", "鱿鱼", "海参", "鲍鱼", "龙虾", "鲈鱼", "鲤鱼",
             "鲫鱼", "草鱼", "带鱼", "三文鱼", "鳕鱼", "黑鱼", "鳝鱼", "生蚝", "蛤蜊",
             "扇贝", "螃蟹", "虾仁", "虾米", "干虾", "紫菜", "海带"],
    "蛋奶豆": ["鸡蛋", "鸭蛋", "鹌鹑蛋", "牛奶", "酸奶", "奶酪", "豆腐", "豆皮",
               "豆腐干", "腐竹", "豆浆", "豆豉", "毛豆腐", "臭豆腐", "鸡蛋", "蛋"],
    "主食": ["米", "糯米", "大米", "面粉", "面条", "挂面", "拉面", "米粉", "粉丝",
            "年糕", "饺子皮", "馄饨皮", "面包", "馒头", "饼", "饺子", "包子", "馄饨",
            "米饭", "粥", "意面", "意大利面", "通心粉", "方便面"],
    "调味料": ["盐", "糖", "醋", "酱油", "生抽", "老抽", "蚝油", "料酒", "味精", "鸡精",
              "花椒", "八角", "桂皮", "香叶", "干辣椒", "辣椒粉", "胡椒粉", "五香粉",
              "十三香", "孜然", "咖喱", "番茄酱", "豆瓣酱", "甜面酱", "芝麻酱", "沙拉酱",
              "芥末", "淀粉", "生粉", "面粉", "面包糠", "食用油", "花生油", "菜籽油",
              "橄榄油", "芝麻油", "香油", "黄油", "猪油", "椰浆", "椰奶", "可乐"],
    "水果坚果": ["柠檬", "橙子", "苹果", "芒果", "菠萝", "椰子", "草莓", "蓝莓",
               "花生", "核桃", "杏仁", "腰果", "芝麻", "松子", "红枣", "枸杞", "桂圆",
               "葡萄干", "山楂"],
}

def classify_ingredient(name):
    """Classify an ingredient into a category."""
    for category, keywords in INGREDIENT_CATEGORIES.items():
        for kw in keywords:
            if kw in name:
                return category
    return "其他"

def parse_difficulty(text):
    """Extract difficulty from star rating."""
    stars = text.count("★")
    if stars <= 0:
        stars = text.count("⭐")
    if stars <= 1:
        return 1  # 简单
    elif stars <= 3:
        return 2  # 中等
    else:
        return 3  # 困难

def estimate_cook_time(step_count, difficulty):
    """Estimate cooking time based on actual parsed step count and difficulty.

    Args:
        step_count: 已解析的实际步骤数
        difficulty: 难度等级 (1/2/3)
    """
    step_count = max(step_count, 2)

    # 基于难度的每步时间估算
    if difficulty == 1:
        minutes = step_count * 3       # 简单菜：每步约3分钟
    elif difficulty == 2:
        minutes = step_count * 4       # 中等菜：每步约4分钟
    else:
        minutes = step_count * 6       # 困难菜：每步约6分钟

    # 合理范围限制
    minutes = max(minutes, 10)         # 最少10分钟
    minutes = min(minutes, 120)        # 最多120分钟

    # 取整到5
    minutes = round(minutes / 5) * 5

    return minutes

def detect_spicy_level(ingredients_text, steps_text):
    """Detect spicy level from ingredients and steps."""
    combined = ingredients_text + steps_text
    count = 0
    for kw in SPICY_KEYWORDS:
        if kw in combined:
            count += 1
    if count == 0:
        return 0
    elif count <= 1:
        return 1
    elif count <= 2:
        return 2
    else:
        return min(count, 5)

def detect_meal_type(name, dish_type, ingredients_text):
    """Detect suitable meal type."""
    breakfast_kw = ["粥", "包子", "馒头", "饼", "蛋", "豆浆", "油条", "煎饼", "三明治", "面包"]
    dinner_kw = ["汤", "羹", "粥"]
    snack_kw = ["甜品", "蛋糕", "饼干", "奶茶", "冰淇淋", "布丁"]

    name_lower = name.lower()
    if dish_type == "早餐" or any(kw in name for kw in breakfast_kw):
        return ["breakfast"]
    if dish_type == "甜品" or dish_type == "饮品" or any(kw in name for kw in snack_kw):
        return ["snack"]
    if dish_type == "汤羹" or any(kw in name for kw in dinner_kw):
        return ["lunch", "dinner"]
    return ["lunch", "dinner"]

def parse_ingredients(text):
    """Parse ingredient list from the 计算 section."""
    ingredients = []
    lines = text.strip().split("\n")
    for line in lines:
        line = line.strip().lstrip("*-•· ").strip()
        if not line or line.startswith("#") or line.startswith("按照") or line.startswith("份量"):
            continue
        # Try to parse: "食材名 数量单位" or "食材名 数量 单位"
        # Pattern: name followed by amount
        m = re.match(r'^(.+?)\s+(\d+\.?\d*)\s*(克|g|kg|千克|斤|两|公斤|ml|毫升|L|升|个|只|条|根|片|块|颗|瓣|勺|汤匙|茶匙|碗|杯|把|束|份|适量|少许|若干)?', line)
        if m:
            name = m.group(1).strip()
            amount = float(m.group(2))
            unit = m.group(3) or "适量"
            # Normalize units
            if unit in ("g", "克"):
                unit = "g"
                amount_g = amount
            elif unit in ("kg", "千克", "公斤"):
                unit = "g"
                amount_g = amount * 1000
            elif unit in ("斤",):
                unit = "g"
                amount_g = amount * 500
            elif unit in ("两",):
                unit = "g"
                amount_g = amount * 50
            elif unit in ("ml", "毫升"):
                unit = "ml"
                amount_g = amount  # approximate
            elif unit in ("L", "升"):
                unit = "ml"
                amount_g = amount * 1000
            else:
                amount_g = amount * 50  # rough estimate
            ingredients.append({
                "name": name,
                "amount": amount,
                "unit": unit,
                "amount_g": round(amount_g, 1),
                "is_main": True,
                "category": classify_ingredient(name),
            })
        else:
            # Just a name, no amount
            name = line.strip()
            if len(name) > 1 and len(name) < 20:
                ingredients.append({
                    "name": name,
                    "amount": None,
                    "unit": "适量",
                    "amount_g": 0,
                    "is_main": False,
                    "category": classify_ingredient(name),
                })
    return ingredients

def parse_steps(text):
    """Parse cooking steps from the 操作 section."""
    steps = []
    lines = text.strip().split("\n")
    step_num = 0
    for line in lines:
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        # Remove list markers
        cleaned = re.sub(r'^\s*[\-\*•·]\s*', '', line)
        cleaned = re.sub(r'^\s*\d+[\.\、]\s*', '', cleaned)
        if not cleaned or len(cleaned) < 3:
            continue
        step_num += 1
        steps.append({"step": step_num, "desc": cleaned})
    return steps

def parse_recipe_file(filepath, category):
    """Parse a single recipe markdown file."""
    try:
        with open(filepath, "r", encoding="utf-8") as f:
            content = f.read()
    except Exception as e:
        return None, str(e)

    if len(content.strip()) < 20:
        return None, "Too short"

    lines = content.split("\n")

    # Extract name from first heading
    name = ""
    for line in lines[:5]:
        m = re.match(r'^\s*#\s+(.+?)(?:的做法)?\s*$', line)
        if m:
            name = m.group(1).strip()
            break
    if not name:
        name = filepath.stem

    # Extract description (text between title and difficulty or first ##)
    description = ""
    in_desc = False
    for line in lines:
        if line.strip().startswith("#"):
            if "的做法" in line:
                in_desc = True
            continue
        if in_desc:
            if "预估烹饪难度" in line or line.strip().startswith("##"):
                break
            if line.strip():
                description += line.strip() + " "
    description = description.strip()[:500]

    # Extract difficulty
    difficulty = 2  # default medium
    for line in lines:
        if "预估烹饪难度" in line or "难度" in line:
            difficulty = parse_difficulty(line)
            break

    # Extract sections
    sections = {}
    current_section = None
    section_content = []
    for line in lines:
        if line.strip().startswith("##"):
            if current_section:
                sections[current_section] = "\n".join(section_content)
            current_section = line.strip().lstrip("#").strip()
            section_content = []
        elif current_section:
            section_content.append(line)
    if current_section:
        sections[current_section] = "\n".join(section_content)

    # Parse ingredients from 计算 section (preferred) or 必备原料
    ingredients_text = sections.get("计算", sections.get("必备原料和工具", ""))
    ingredients = parse_ingredients(ingredients_text)

    # If no ingredients parsed from 计算, try 必备原料
    if not ingredients:
        raw_list = sections.get("必备原料和工具", "")
        for line in raw_list.strip().split("\n"):
            line = line.strip().lstrip("*-•· ").strip()
            if line and len(line) > 1 and len(line) < 20:
                ingredients.append({
                    "name": line,
                    "amount": None,
                    "unit": "适量",
                    "amount_g": 0,
                    "is_main": False,
                    "category": classify_ingredient(line),
                })

    # Parse steps from 操作
    steps_text = sections.get("操作", "")
    steps = parse_steps(steps_text)

    # Tips from 附加内容
    tips = sections.get("附加内容", "").strip()

    # Detect properties
    all_ingredients = " ".join(i["name"] for i in ingredients)
    spicy_level = detect_spicy_level(all_ingredients, steps_text + " " + content)
    cook_time = estimate_cook_time(len(steps), difficulty)
    meal_type = detect_meal_type(name, category["dish_type"], all_ingredients)

    # Detect suitable crowd
    suitable_children = spicy_level <= 1 and not any(kw in content for kw in CHILDREN_EXCLUDE)
    suitable_elder = spicy_level <= 2

    # Build recipe object
    recipe = {
        "name": name,
        "description": description,
        "category": category_name,
        "dish_type": category["dish_type"],
        "difficulty": difficulty,
        "cook_time_min": cook_time,
        "spicy_level": spicy_level,
        "meal_type": meal_type,
        "suitable_children": suitable_children,
        "suitable_elder": suitable_elder,
        "default_servings": 2,
        "ingredients": ingredients,
        "steps": steps,
        "tips": tips,
        "source": "HowToCook",
        "source_path": str(filepath.relative_to(DISHES_DIR)),
    }
    return recipe, None

# Main parsing
recipes = []
errors = []
all_ingredients = {}

for category_name in os.listdir(DISHES_DIR):
    category_path = DISHES_DIR / category_name
    if not category_path.is_dir() or category_name == "template":
        continue

    cat_info = CATEGORY_MAP.get(category_name, {"dish_type": "其他", "default_meal": "lunch"})

    # Find all .md files in this category (including subdirectories)
    for md_file in sorted(category_path.rglob("*.md")):
        recipe, err = parse_recipe_file(md_file, cat_info)
        if recipe:
            recipe["id"] = len(recipes) + 1
            recipe["category"] = cat_info["dish_type"]
            recipes.append(recipe)
            # Collect ingredients for stats
            for ing in recipe["ingredients"]:
                key = ing["name"]
                if key not in all_ingredients:
                    all_ingredients[key] = {
                        "name": key,
                        "category": ing["category"],
                        "count": 0,
                        "recipes": [],
                    }
                all_ingredients[key]["count"] += 1
                all_ingredients[key]["recipes"].append(recipe["name"])
        else:
            errors.append(f"{md_file}: {err}")

# Build synonyms (ingredient name variants)
SYNONYM_GROUPS = [
    ("番茄", ["西红柿", "洋柿子"]),
    ("土豆", ["马铃薯", "洋芋", "山药蛋"]),
    ("玉米", ["苞米", "棒子", "包谷"]),
    ("花菜", ["花椰菜", "菜花", "椰菜花"]),
    ("里脊", ["里脊肉", "猪里脊"]),
    ("鸡蛋", ["蛋", "鸡子"]),
    ("香菜", ["芫荽"]),
    ("西兰花", ["西蓝花", "绿花菜"]),
    ("豇豆", ["豆角", "长豆角", "带豆"]),
    ("菠萝", ["凤梨"]),
    ("生粉", ["淀粉", "太白粉", "薯粉"]),
    ("料酒", ["黄酒"]),
    ("小葱", ["香葱", "青葱"]),
    ("老抽", ["酱油"]),
    ("蚝油", ["牡蛎油"]),
    ("芝麻油", ["香油", "麻油"]),
    ("白菜", ["大白菜", "娃娃菜"]),
    ("猪肉", ["猪"]),
    ("牛肉", ["牛"]),
    ("鸡肉", ["鸡"]),
]

synonyms = {}
for canonical, variants in SYNONYM_GROUPS:
    synonyms[canonical] = variants
    for v in variants:
        synonyms[v] = [canonical] + [x for x in variants if x != v]

# 后处理：修正分类
# 含鸡蛋/蛋的素菜 → 荤菜（中国烹饪中蛋菜算荤菜）
EGG_KEYWORDS = ["鸡蛋", "蛋", "鹌鹑蛋", "鸭蛋"]
for r in recipes:
    if r["category"] == "素菜":
        ing_names = " ".join(i["name"] for i in r.get("ingredients", []))
        if any(kw in r["name"] or kw in ing_names for kw in EGG_KEYWORDS):
            r["category"] = "荤菜"
            r["dish_type"] = "荤菜"

# Save outputs
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

with open(OUTPUT_DIR / "recipes.json", "w", encoding="utf-8") as f:
    json.dump(recipes, f, ensure_ascii=False, indent=2)

# Ingredient stats - top ingredients
ingredient_stats = sorted(all_ingredients.values(), key=lambda x: -x["count"])
with open(OUTPUT_DIR / "ingredients_stats.json", "w", encoding="utf-8") as f:
    json.dump(ingredient_stats[:200], f, ensure_ascii=False, indent=2)

with open(OUTPUT_DIR / "synonyms.json", "w", encoding="utf-8") as f:
    json.dump(synonyms, f, ensure_ascii=False, indent=2)

# Report
report = f"""HowToCook Recipe Parsing Report
================================
Total recipes parsed: {len(recipes)}
Parse errors: {len(errors)}
Unique ingredients: {len(all_ingredients)}

By category:
"""
category_counts = {}
for r in recipes:
    cat = r["dish_type"]
    category_counts[cat] = category_counts.get(cat, 0) + 1
for cat, count in sorted(category_counts.items(), key=lambda x: -x[1]):
    report += f"  {cat}: {count}\n"

report += f"\nDifficulty distribution:\n"
diff_counts = {1: 0, 2: 0, 3: 0}
for r in recipes:
    diff_counts[r["difficulty"]] = diff_counts.get(r["difficulty"], 0) + 1
for d, c in sorted(diff_counts.items()):
    labels = {1: "简单", 2: "中等", 3: "困难"}
    report += f"  {labels[d]}: {c}\n"

if errors:
    report += f"\nErrors ({len(errors)}):\n"
    for e in errors[:10]:
        report += f"  {e}\n"

with open(OUTPUT_DIR / "report.txt", "w", encoding="utf-8") as f:
    f.write(report)

print(report)
print(f"\nOutput saved to {OUTPUT_DIR}")
