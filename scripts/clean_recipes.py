"""清理 recipes.json 中的 Markdown 残留内容"""
import json
import re
import sys
import os

sys.stdout.reconfigure(encoding='utf-8')

RECIPES_PATH = os.path.join(os.path.dirname(__file__), '..', 'backend', 'data', 'recipes.json')

IMAGE_ONLY = re.compile(r'^!\[.*?\]\(.*?\)$')
LEADING_IMAGE = re.compile(r'^!\[.*?\]\(.*?\)\s*')
BOILERPLATE = '如果您遵循本指南的制作流程而发现有问题或可以改进的流程，请提出 Issue 或 Pull request 。'


def clean_recipes():
    with open(RECIPES_PATH, 'r', encoding='utf-8') as f:
        recipes = json.load(f)

    steps_removed = 0
    tips_cleaned = 0
    desc_cleaned = 0

    for recipe in recipes:
        # 1. 清理纯图片步骤
        original_len = len(recipe.get('steps', []))
        cleaned_steps = []
        for s in recipe.get('steps', []):
            desc = s.get('desc', '').strip()
            if IMAGE_ONLY.match(desc):
                continue
            cleaned_steps.append(s)
        removed = original_len - len(cleaned_steps)
        steps_removed += removed

        # 重新编号
        for i, s in enumerate(cleaned_steps):
            s['step'] = i + 1
        recipe['steps'] = cleaned_steps

        # 2. 清理 tips
        tips = recipe.get('tips', '') or ''
        if tips:
            original_tips = tips
            # 移除样板文字
            tips = tips.replace(BOILERPLATE, '')
            # 移除图片行
            lines = tips.split('\n')
            lines = [l for l in lines if not IMAGE_ONLY.match(l.strip())]
            tips = '\n'.join(lines).strip()
            if tips != (original_tips or '').strip():
                tips_cleaned += 1
            recipe['tips'] = tips if tips else None

        # 3. 清理 description 开头的图片
        desc = recipe.get('description', '') or ''
        if desc:
            new_desc = LEADING_IMAGE.sub('', desc).strip()
            if new_desc != desc.strip():
                desc_cleaned += 1
            recipe['description'] = new_desc if new_desc else None

    with open(RECIPES_PATH, 'w', encoding='utf-8') as f:
        json.dump(recipes, f, ensure_ascii=False, indent=2)

    print(f'清理完成:')
    print(f'  移除纯图片步骤: {steps_removed} 个')
    print(f'  清理 tips 样板: {tips_cleaned} 个')
    print(f'  清理 description 图片: {desc_cleaned} 个')
    print(f'  总菜谱数: {len(recipes)}')


if __name__ == '__main__':
    clean_recipes()
