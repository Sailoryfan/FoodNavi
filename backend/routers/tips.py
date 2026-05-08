"""烹饪技巧路由"""
import os
import re
from fastapi import APIRouter, HTTPException
from schemas import ApiResponse

router = APIRouter(prefix="/api/tips", tags=["技巧"])

# HowToCook 目录
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HOWTOCOOK_DIR = os.path.join(PROJECT_ROOT, "..", "data", "HowToCook")
TIPS_DIR = os.path.join(HOWTOCOOK_DIR, "tips")

ALLOWED_DIRS = [
    TIPS_DIR,
    os.path.join(HOWTOCOOK_DIR, "dishes", "condiment"),
    os.path.join(HOWTOCOOK_DIR, "breakfast"),
]

# 知识库分类映射
CATEGORY_MAP = {
    "learn": "烹饪技巧",
    "advanced": "进阶技巧",
    "": "基础知识",
}


@router.get("/list", response_model=ApiResponse)
def list_tips():
    """获取知识库文章列表（按分类）"""
    categories = {}
    for cat_key, cat_name in CATEGORY_MAP.items():
        categories[cat_name] = []

    if not os.path.isdir(TIPS_DIR):
        return ApiResponse(data={"categories": []})

    # 扫描 tips 目录及子目录
    for root, dirs, files in os.walk(TIPS_DIR):
        for f in files:
            if not f.endswith('.md'):
                continue
            filepath = os.path.join(root, f)
            rel = os.path.relpath(filepath, TIPS_DIR).replace('\\', '/')
            # 确定分类
            if '/' in rel:
                sub_dir = rel.split('/')[0]
                cat_name = CATEGORY_MAP.get(sub_dir, "基础知识")
            else:
                cat_name = "基础知识"

            # 读取标题和摘要
            try:
                with open(filepath, 'r', encoding='utf-8') as fh:
                    content = fh.read()
            except Exception:
                continue

            title_match = re.match(r'^#\s+(.+)', content)
            title = title_match.group(1).strip() if title_match else f.replace('.md', '')

            # 提取摘要（去掉标题后的前 80 字）
            body = re.sub(r'^#\s+.+', '', content, count=1).strip()
            summary = re.sub(r'\s+', ' ', body)[:80]

            categories.setdefault(cat_name, []).append({
                "title": title,
                "filename": f.replace('.md', ''),
                "category": cat_name,
                "summary": summary,
            })

    # 转为列表格式，过滤空分类
    result = [
        {"name": name, "articles": articles}
        for name, articles in categories.items()
        if articles
    ]
    return ApiResponse(data={"categories": result})


def _resolve_tip_path(tip_name: str) -> str | None:
    """根据名称查找技巧文件，搜索所有允许的目录。"""
    clean = tip_name.replace('..', '').replace('\\', '/').strip('/')
    if not clean or '/' in clean:
        return None

    for base in ALLOWED_DIRS:
        if not os.path.isdir(base):
            continue
        for root, dirs, files in os.walk(base):
            for f in files:
                name_no_ext = f.replace('.md', '')
                if name_no_ext == clean or f == clean:
                    return os.path.join(root, f)
    return None


@router.get("/{tip_name}", response_model=ApiResponse)
def get_tip(tip_name: str):
    """获取烹饪技巧内容"""
    path = _resolve_tip_path(tip_name)
    if not path:
        raise HTTPException(status_code=404, detail="技巧不存在")

    try:
        with open(path, 'r', encoding='utf-8') as f:
            content = f.read()
    except Exception:
        raise HTTPException(status_code=500, detail="读取失败")

    title_match = re.match(r'^#\s+(.+)', content)
    title = title_match.group(1).strip() if title_match else tip_name

    return ApiResponse(data={
        "title": title,
        "content": content,
    })
