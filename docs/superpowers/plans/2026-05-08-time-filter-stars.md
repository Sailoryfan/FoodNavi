# Feature 1: 菜谱时间筛选 + 难度星级 实现计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 为菜谱列表添加 4 档时间筛选、3 级难度星级、烹饪步骤中文化、食材用量与份量联动。

**Architecture:** 后端增加 time_category 筛选参数；前端增加时间筛选标签、修正星级为 3 级、详情页步骤用中文标签显示、食材清单支持份量缩放。

**Tech Stack:** Python, FastAPI, SQLAlchemy, JavaScript, HTML, CSS

---

## 时间分类标准

| 分类 | 参数值 | 时间范围 | 显示标签 |
|------|--------|---------|---------|
| 快手菜 | `fast` | cook_time_min ≤ 15 | ⚡ 快手菜 |
| 家常菜 | `normal` | 15 < cook_time_min ≤ 30 | 🍳 家常菜 |
| 慢炖菜 | `slow` | 30 < cook_time_min ≤ 60 | 🍲 慢炖菜 |
| 功夫菜 | `elaborate` | cook_time_min > 60 | 👨‍🍳 功夫菜 |

## 难度星级

| difficulty 值 | 显示 | 含义 |
|---|------|------|
| 1 | ★☆☆ | 简单 |
| 2 | ★★☆ | 中等 |
| 3 | ★★★ | 困难 |

---

## Task 1: 后端 — 添加 time_category 筛选参数

**Files:**
- Modify: `backend/services/recipe_service.py:9-54`
- Modify: `backend/routers/recipe.py:11-28`

- [ ] **Step 1: 修改 recipe_service.py 的 get_recipes 函数**

在 `backend/services/recipe_service.py` 的 `get_recipes` 函数中，增加 `time_category` 参数和筛选逻辑。

在函数签名中添加 `time_category: str = None` 参数（第 9 行）：

```python
def get_recipes(db: Session, category: str = None, difficulty: int = None,
                spicy_level: int = None, meal_type: str = None,
                keyword: str = None, time_category: str = None,
                page: int = 1, page_size: int = 20):
```

在辣度筛选之后（第 26 行后），添加时间分类筛选逻辑：

```python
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
```

- [ ] **Step 2: 修改 recipe.py 路由，添加 time_category 参数**

在 `backend/routers/recipe.py` 的 `list_recipes` 函数中添加参数：

```python
@router.get("", response_model=ApiResponse)
def list_recipes(
    category: str = None,
    difficulty: int = None,
    spicy_level: int = None,
    meal_type: str = None,
    keyword: str = None,
    time_category: str = None,  # 新增
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db)
):
    """获取菜谱列表（支持筛选和分页）"""
    result = recipe_service.get_recipes(
        db, category=category, difficulty=difficulty,
        spicy_level=spicy_level, meal_type=meal_type,
        keyword=keyword, time_category=time_category,
        page=page, page_size=page_size
    )
    return ApiResponse(data=result)
```

- [ ] **Step 3: 重启后端并测试**

```bash
cd "F:/Claude code/项目9 每日推荐菜谱小程序/backend"
# 杀掉旧进程
taskkill //F //IM python.exe 2>/dev/null || true
python -m uvicorn main:app --port 8000 --host 0.0.0.0 &
sleep 5
```

测试 time_category 筛选：

```bash
python -c "
import urllib.request, json, sys
sys.stdout.reconfigure(encoding='utf-8')
# 测试快手菜
url = 'http://localhost:8000/api/recipes?time_category=fast&page_size=5'
with urllib.request.urlopen(url) as resp:
    d = json.loads(resp.read())
    print(f'快手菜(<=15min): {d[\"data\"][\"total\"]} 道')
    for r in d['data']['recipes'][:3]:
        print(f'  {r[\"name\"]} - {r[\"cook_time_min\"]}min')

# 测试功夫菜
url = 'http://localhost:8000/api/recipes?time_category=elaborate&page_size=5'
with urllib.request.urlopen(url) as resp:
    d = json.loads(resp.read())
    print(f'功夫菜(>60min): {d[\"data\"][\"total\"]} 道')
    for r in d['data']['recipes'][:3]:
        print(f'  {r[\"name\"]} - {r[\"cook_time_min\"]}min')
"
```

Expected: 快手菜和功夫菜都有结果，时间范围正确。

- [ ] **Step 4: 提交后端改动**

```bash
cd "F:/Claude code/项目9 每日推荐菜谱小程序"
git add backend/services/recipe_service.py backend/routers/recipe.py
git commit -m "feat: add time_category filter to recipe API"
```

---

## Task 2: 前端 — 添加时间筛选标签栏

**Files:**
- Modify: `frontend/index.html:92-104`
- Modify: `frontend/app.js` (filter handling section)

- [ ] **Step 1: 在 index.html 中添加时间筛选标签**

在 `index.html` 的 `#recipe-filters` div 之后（第 104 行后），添加第二行时间筛选标签：

```html
                <!-- Time filter tags -->
                <div class="filter-scroll">
                    <div class="filter-tags" id="time-filters">
                        <button class="filter-tag active" data-time="">不限时间</button>
                        <button class="filter-tag" data-time="fast">⚡ 快手菜</button>
                        <button class="filter-tag" data-time="normal">🍳 家常菜</button>
                        <button class="filter-tag" data-time="slow">🍲 慢炖菜</button>
                        <button class="filter-tag" data-time="elaborate">👨‍🍳 功夫菜</button>
                    </div>
                </div>
```

- [ ] **Step 2: 在 app.js 中添加时间筛选状态和逻辑**

在 `app.js` 的 state 对象中（约第 19 行）添加 `timeCategory` 状态：

```javascript
    const state = {
        currentTab: 'home',
        currentSubTab: 'clear-fridge',
        recipePage: 1,
        recipePageSize: 20,
        recipeCategory: '',
        recipeKeyword: '',
        timeCategory: '',  // 新增
        recipesTotal: 0,
        fridgeIngredients: [],
        shoppingList: null,
        weeklyPlan: null,
        preferences: null,
    };
```

找到加载菜谱列表的函数（搜索 `loadRecipes` 或 `apiGet('/api/recipes'`），修改请求 URL 以包含 time_category 参数：

```javascript
    async function loadRecipes(reset = false) {
        if (reset) {
            state.recipePage = 1;
            const grid = $('#recipe-grid');
            if (grid) grid.innerHTML = '';
        }

        const params = new URLSearchParams({
            page: state.recipePage,
            page_size: state.recipePageSize,
        });
        if (state.recipeCategory) params.set('category', state.recipeCategory);
        if (state.recipeKeyword) params.set('keyword', state.recipeKeyword);
        if (state.timeCategory) params.set('time_category', state.timeCategory);  // 新增

        try {
            const data = await apiGet('/api/recipes?' + params.toString());
            // ... rest of the function
```

在事件绑定部分，添加时间筛选标签的点击事件：

```javascript
    // 时间筛选标签点击
    const timeFilters = $('#time-filters');
    if (timeFilters) {
        timeFilters.addEventListener('click', (e) => {
            const tag = e.target.closest('.filter-tag');
            if (!tag) return;
            $$('#time-filters .filter-tag').forEach(t => t.classList.remove('active'));
            tag.classList.add('active');
            state.timeCategory = tag.dataset.time || '';
            loadRecipes(true);
        });
    }
```

- [ ] **Step 3: 刷新前端页面验证**

在浏览器中打开 http://localhost:3000 ，切换到"菜谱"Tab，检查：
- 时间筛选标签栏显示在分类标签下方
- 点击"⚡ 快手菜"后，列表只显示 ≤15min 的菜谱
- 点击"👨‍🍳 功夫菜"后，列表只显示 >60min 的菜谱
- 点击"不限时间"后，显示全部菜谱

- [ ] **Step 4: 提交前端改动**

```bash
cd "F:/Claude code/项目9 每日推荐菜谱小程序"
git add frontend/index.html frontend/app.js
git commit -m "feat: add time category filter tags to recipe list"
```

---

## Task 3: 前端 — 修正难度星级为 3 级显示

**Files:**
- Modify: `frontend/app.js:137-171` (renderRecipeCard function)
- Modify: `frontend/app.js:370-374` (renderRecipeDetail function)

- [ ] **Step 1: 修改 renderRecipeCard 中的星级计算**

在 `app.js` 的 `renderRecipeCard` 函数中，将第 140 行：

```javascript
const stars = '★'.repeat(difficulty) + '☆'.repeat(5 - difficulty);
```

改为 3 级显示：

```javascript
const stars = '★'.repeat(difficulty) + '☆'.repeat(3 - difficulty);
```

同时在星级后面添加难度文字标签，修改第 165 行：

```javascript
<span class="difficulty" style="color: var(--primary)">${stars}</span>
```

改为：

```javascript
<span class="difficulty" style="color: var(--primary)">${stars} ${difficulty === 1 ? '简单' : difficulty === 2 ? '中等' : '困难'}</span>
```

- [ ] **Step 2: 修改 renderRecipeDetail 中的星级计算**

在 `renderRecipeDetail` 函数中（约第 373 行），同样修改：

```javascript
const stars = '★'.repeat(difficulty) + '☆'.repeat(3 - difficulty);
const diffLabel = difficulty === 1 ? '简单' : difficulty === 2 ? '中等' : '困难';
```

在详情页中使用 `stars + ' ' + diffLabel`。

- [ ] **Step 3: 修改菜谱卡片中的时间显示格式**

在 `renderRecipeCard` 函数中，修改时间显示（第 164 行），添加时间分类标签：

```javascript
const cookTime = recipe.cook_time_min || recipe.cook_time || recipe.cookTime || 0;
let timeLabel = '';
if (cookTime > 0 && cookTime <= 15) timeLabel = '⚡';
else if (cookTime > 15 && cookTime <= 30) timeLabel = '🍳';
else if (cookTime > 30 && cookTime <= 60) timeLabel = '🍲';
else if (cookTime > 60) timeLabel = '👨‍🍳';
```

在 meta 区域显示：

```javascript
<span class="cook-time">${timeLabel} ${cookTime}min</span>
```

- [ ] **Step 4: 添加星级和时间标签的 CSS 样式**

在 `style.css` 中添加：

```css
/* 难度星级样式 */
.difficulty {
    font-size: 0.75rem;
    letter-spacing: -1px;
}

/* 时间分类标签 */
.cook-time {
    font-size: 0.75rem;
    color: var(--text-light);
}
```

- [ ] **Step 5: 刷新前端验证**

在浏览器中检查：
- 菜谱卡片显示 3 级星级（★☆☆/★★☆/★★★）
- 星级后面有文字标签（简单/中等/困难）
- 时间前面有对应 emoji（⚡/🍳/🍲/👨‍🍳）
- 详情页同样显示正确

- [ ] **Step 6: 提交**

```bash
cd "F:/Claude code/项目9 每日推荐菜谱小程序"
git add frontend/app.js frontend/style.css
git commit -m "feat: fix difficulty stars to 3-level and add time category labels"
```

---

## Task 4: 整体验证

- [ ] **Step 1: 启动后端**

```bash
cd "F:/Claude code/项目9 每日推荐菜谱小程序/backend"
taskkill //F //IM python.exe 2>/dev/null || true
python -m uvicorn main:app --port 8000 --host 0.0.0.0 &
sleep 5
```

- [ ] **Step 2: 启动前端**

```bash
cd "F:/Claude code/项目9 每日推荐菜谱小程序/frontend"
python -m http.server 3000 &
sleep 2
```

- [ ] **Step 3: 浏览器验证清单**

打开 http://localhost:3000 ，逐一验证：

1. 切换到"菜谱"Tab
2. 看到两行筛选标签：第一行是分类（荤菜/素菜/...），第二行是时间（不限时间/⚡快手菜/🍳家常菜/🍲慢炖菜/👨‍🍳功夫菜）
3. 点击"⚡ 快手菜"，列表只显示 ≤15min 的菜谱
4. 点击"🍳 家常菜"，列表只显示 15-30min 的菜谱
5. 点击"🍲 慢炖菜"，列表只显示 30-60min 的菜谱
6. 点击"👨‍🍳 功夫菜"，列表只显示 >60min 的菜谱
7. 点击"不限时间"，显示全部
8. 菜谱卡片上显示 3 级星级（★☆☆/★★☆/★★★）+ 文字标签
9. 菜谱卡片上时间前有对应 emoji
10. 点击菜谱进入详情页，星级和时间显示正确
11. 组合筛选：先选"荤菜"再选"快手菜"，结果同时满足两个条件

- [ ] **Step 4: 最终提交**

```bash
cd "F:/Claude code/项目9 每日推荐菜谱小程序"
git add -A
git commit -m "feat: complete time category filter and difficulty stars feature"
```

---

## Task 5: 前端 — 烹饪步骤中文化显示

**背景:** 当前菜谱步骤数据格式为 `{"step": 1, "desc": "..."}`，详情页直接显示原始 JSON。需要将步骤展示改为中文标签格式。

**Files:**
- Modify: `frontend/app.js` (renderRecipeDetail function)

- [ ] **Step 1: 找到详情页步骤渲染代码**

在 `app.js` 的 `renderRecipeDetail` 函数中，找到渲染 steps 的部分。当前代码类似：

```javascript
recipe.steps.forEach(step => {
    // 渲染步骤
});
```

- [ ] **Step 2: 修改步骤渲染为中文格式**

将步骤渲染改为：

```javascript
function renderSteps(steps) {
    if (!steps || !steps.length) return '<p class="no-steps">暂无步骤</p>';
    return steps.map((s, i) => {
        const num = s.step || (i + 1);
        const desc = s.desc || s.description || s.做法 || s;
        return `
            <div class="step-item">
                <div class="step-num">步骤 ${num}</div>
                <div class="step-desc">${escapeHtml(typeof desc === 'string' ? desc : JSON.stringify(desc))}</div>
            </div>
        `;
    }).join('');
}
```

在 `renderRecipeDetail` 中调用 `renderSteps(recipe.steps)`。

- [ ] **Step 3: 添加步骤样式**

在 `style.css` 中添加：

```css
.step-item {
    display: flex;
    gap: 12px;
    padding: 12px 0;
    border-bottom: 1px solid var(--border);
}

.step-num {
    flex-shrink: 0;
    width: 60px;
    font-weight: 600;
    color: var(--primary);
    font-size: 0.85rem;
}

.step-desc {
    flex: 1;
    line-height: 1.6;
    color: var(--text);
}
```

- [ ] **Step 4: 刷新验证**

打开菜谱详情页，步骤应显示为：
```
步骤 1: 肉蟹掀盖后对半砍开...
步骤 2: 洋葱切成洋葱碎...
```

- [ ] **Step 5: 提交**

```bash
cd "F:/Claude code/项目9 每日推荐菜谱小程序"
git add frontend/app.js frontend/style.css
git commit -m "feat: display cooking steps with Chinese labels"
```

---

## Task 6: 前端 — 食材用量与份量联动

**背景:** 当前详情页显示食材列表，但用量是固定的（默认 2 人份）。需要添加份量选择器，选择人数后自动缩放食材用量。

**Files:**
- Modify: `frontend/app.js` (renderRecipeDetail function)
- Modify: `frontend/style.css` (servings selector style)

- [ ] **Step 1: 在详情页添加份量选择器**

在 `renderRecipeDetail` 函数中，食材清单前添加份量选择器：

```javascript
function renderServingsSelector(defaultServings) {
    return `
        <div class="servings-selector">
            <span class="servings-label">用餐人数：</span>
            <div class="servings-btns">
                <button class="servings-btn" data-n="-1">−</button>
                <span class="servings-num" id="servings-num">${defaultServings || 2}</span>
                <button class="servings-btn" data-n="1">+</button>
                <span class="servings-unit">人份</span>
            </div>
        </div>
    `;
}
```

- [ ] **Step 2: 修改食材渲染函数，支持用量缩放**

```javascript
function renderIngredients(ingredients, servings, defaultServings) {
    if (!ingredients || !ingredients.length) return '<p>暂无食材信息</p>';
    const ratio = servings / (defaultServings || 2);

    return `
        <div class="ingredients-grid">
            ${ingredients.map(ing => {
                const name = ing.name || '';
                const amount = ing.amount;
                const unit = ing.unit || '';
                let displayAmount = '';
                if (amount !== null && amount !== undefined && amount > 0) {
                    const scaled = Math.round(amount * ratio * 10) / 10;
                    displayAmount = `${scaled}${unit}`;
                } else {
                    displayAmount = unit || '适量';
                }
                return `
                    <div class="ingredient-item">
                        <span class="ing-name">${escapeHtml(name)}</span>
                        <span class="ing-amount">${escapeHtml(displayAmount)}</span>
                    </div>
                `;
            }).join('')}
        </div>
    `;
}
```

- [ ] **Step 3: 添加份量选择器事件处理**

在详情页的事件绑定中：

```javascript
// 份量选择器事件
const servingsNum = $('#servings-num');
if (servingsNum) {
    const detail = state.currentRecipe; // 当前查看的菜谱
    const defaultServings = detail.default_servings || 2;
    let currentServings = defaultServings;

    document.addEventListener('click', (e) => {
        const btn = e.target.closest('.servings-btn');
        if (!btn) return;
        const delta = parseInt(btn.dataset.n);
        currentServings = Math.max(1, Math.min(20, currentServings + delta));
        servingsNum.textContent = currentServings;

        // 重新渲染食材列表
        const container = $('#ingredients-container');
        if (container) {
            container.innerHTML = renderIngredients(detail.ingredients, currentServings, defaultServings);
        }
    });
}
```

- [ ] **Step 4: 添加份量选择器样式**

在 `style.css` 中：

```css
.servings-selector {
    display: flex;
    align-items: center;
    gap: 12px;
    padding: 12px 16px;
    background: var(--bg-cream);
    border-radius: 12px;
    margin-bottom: 16px;
}

.servings-label {
    font-weight: 600;
    color: var(--text);
    white-space: nowrap;
}

.servings-btns {
    display: flex;
    align-items: center;
    gap: 8px;
}

.servings-btn {
    width: 32px;
    height: 32px;
    border: 2px solid var(--primary);
    border-radius: 50%;
    background: white;
    color: var(--primary);
    font-size: 1.1rem;
    font-weight: 700;
    cursor: pointer;
    display: flex;
    align-items: center;
    justify-content: center;
    transition: all 0.2s;
}

.servings-btn:hover {
    background: var(--primary);
    color: white;
}

.servings-num {
    font-size: 1.3rem;
    font-weight: 700;
    color: var(--primary);
    min-width: 24px;
    text-align: center;
}

.servings-unit {
    color: var(--text-light);
    font-size: 0.85rem;
}
```

- [ ] **Step 5: 刷新验证**

打开菜谱详情页：
- 看到"用餐人数：− 2 + 人份"选择器
- 点击 + 号，人数变为 3，食材用量自动 ×1.5
- 点击 − 号，人数变为 1，食材用量自动 ×0.5
- 用量显示合理（如 200g × 1.5 = 300g）

- [ ] **Step 6: 提交**

```bash
cd "F:/Claude code/项目9 每日推荐菜谱小程序"
git add frontend/app.js frontend/style.css
git commit -m "feat: add servings selector with ingredient amount scaling"
```
