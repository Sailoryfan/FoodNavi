"""项目配置"""
import os

# 项目根目录
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# 数据目录
DATA_DIR = os.path.join(BASE_DIR, "data")

# 数据库路径 (SQLite)
DATABASE_PATH = os.path.join(DATA_DIR, "zhishifangzhou.db")
DATABASE_URL = f"sqlite:///{DATABASE_PATH}"

# 数据文件路径
RECIPES_JSON = os.path.join(DATA_DIR, "recipes.json")
INGREDIENTS_JSON = os.path.join(DATA_DIR, "ingredients_stats.json")
SYNONYMS_JSON = os.path.join(DATA_DIR, "synonyms.json")
