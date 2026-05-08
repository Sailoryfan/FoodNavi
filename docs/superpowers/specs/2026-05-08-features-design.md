# 知食方舟 — 新功能设计文档

日期: 2026-05-08
状态: 已批准
开发顺序: 从简到难渐进式

## 总览

5 个新功能，按优先级排序：

1. 菜谱时间筛选 + 难度星级（UI 增强）
2. 用户注册登录系统
3. 菜谱收藏系统
4. 营养追踪报告
5. 菜谱图片搜索 Agent

---

## 功能 1：菜谱时间筛选 + 难度星级

### 时间分类

基于 `cook_time_min` 字段自动归类，4 档：

| 分类 | 参数值 | 时间范围 | 显示标签 |
|------|--------|---------|---------|
| 快手菜 | `fast` | ≤15 min | ⚡ 快手菜 |
| 家常菜 | `normal` | 15-30 min | 🍳 家常菜 |
| 慢炖菜 | `slow` | 30-60 min | 🍲 慢炖菜 |
| 功夫菜 | `elaborate` | >60 min | 👨‍🍳 功夫菜 |

### 难度星级

3 级，复用现有 `difficulty` 字段（1/2/3）：

| 值 | 显示 | 含义 |
|---|------|------|
| 1 | ★☆☆ | 简单 |
| 2 | ★★☆ | 中等 |
| 3 | ★★★ | 困难 |

### 后端改动

- `routers/recipe.py`：`GET /api/recipes` 增加 `time_category` 查询参数
  - `fast`: `cook_time_min <= 15`
  - `normal`: `15 < cook_time_min <= 30`
  - `slow`: `30 < cook_time_min <= 60`
  - `elaborate`: `cook_time_min > 60`

### 前端改动

- `app.js`：菜谱列表页增加时间筛选标签栏（横向滚动），菜谱卡片渲染增加难度星级 + 烹饪时间
- `style.css`：星级样式、时间标签样式
- `index.html`：筛选标签栏 HTML 结构

### 不改动

数据库模型、推荐引擎、其他页面

---

## 功能 2：用户注册登录系统

### 方案

Web 测试版使用简单的用户名+密码登录（后期迁移到微信 OAuth）。

### 数据库

新增 `users` 表：

```sql
CREATE TABLE users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username VARCHAR(50) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    nickname VARCHAR(50),
    avatar_url VARCHAR(500),
    openid VARCHAR(100),  -- 微信 openid，后期用
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);
```

### 后端

- `routers/auth.py`：
  - `POST /api/auth/register` — 注册
  - `POST /api/auth/login` — 登录，返回 JWT token
  - `GET /api/auth/me` — 获取当前用户信息
- `utils/auth.py`：JWT token 生成/验证，密码哈希（bcrypt）
- 中间件：受保护的路由需要 token

### 前端

- 登录/注册弹窗（首次使用时弹出）
- 顶部显示用户昵称
- Token 存储在 localStorage

---

## 功能 3：菜谱收藏系统

### 数据库

复用现有 `user_recipe_pool` 表，增加 `is_favorite` 字段：

```sql
ALTER TABLE user_recipe_pool ADD COLUMN is_favorite BOOLEAN DEFAULT 0;
```

### 后端

- `routers/favorites.py`：
  - `POST /api/favorites/{recipe_id}` — 收藏
  - `DELETE /api/favorites/{recipe_id}` — 取消收藏
  - `GET /api/favorites` — 收藏列表（分页）
  - `GET /api/favorites/check/{recipe_id}` — 检查是否已收藏

### 前端

- 菜谱详情页：收藏按钮（心形图标，点击切换状态）
- 菜谱卡片：收藏状态标识
- "我的"页面：收藏列表入口
- 收藏动画效果

---

## 功能 4：营养追踪报告

### 数据来源

从菜谱的食材和份量估算营养成分（基于《中国食物成分表》参考数据）。

### 数据库

新增 `nutrition_data` 表：

```sql
CREATE TABLE nutrition_data (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ingredient_name VARCHAR(100) UNIQUE NOT NULL,
    calories_per_100g FLOAT,  -- kcal
    protein_per_100g FLOAT,   -- g
    fat_per_100g FLOAT,       -- g
    carbs_per_100g FLOAT,     -- g
    fiber_per_100g FLOAT,     -- g
    vitamin_c_per_100g FLOAT, -- mg
    calcium_per_100g FLOAT,   -- mg
    iron_per_100g FLOAT       -- mg
);
```

新增 `nutrition_logs` 表：

```sql
CREATE TABLE nutrition_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    date VARCHAR(10) NOT NULL,  -- "2026-05-08"
    recipe_id INTEGER,
    meal_type VARCHAR(20),
    calories FLOAT,
    protein FLOAT,
    fat FLOAT,
    carbs FLOAT,
    fiber FLOAT,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);
```

### 后端

- `services/nutrition_service.py`：
  - `calculate_recipe_nutrition(recipe_id)` — 根据食材估算营养
  - `log_nutrition(user_id, recipe_id, date)` — 记录摄入
  - `get_daily_report(user_id, date)` — 每日报告
  - `get_weekly_report(user_id, start_date)` — 每周报告
- `routers/nutrition.py`：
  - `GET /api/nutrition/daily?date=2026-05-08`
  - `GET /api/nutrition/weekly?start=2026-05-01`
  - `POST /api/nutrition/log` — 记录摄入

### 前端

- 营养报告页面（Tab 助手下的子页面）
- 雷达图/进度条可视化（Canvas 或 CSS）
- 每日/每周切换
- 营养缺口提醒

---

## 功能 5：菜谱图片搜索 Agent

### 方案

独立 Agent，搜索每道菜谱对应的图片，下载到本地，提供检查模式。

### 目录结构

```
backend/static/recipe_images/
├── 咖喱炒蟹.jpg
├── 可乐鸡翅.jpg
├── ...
└── _review.html  -- 检查模式页面
```

### 流程

1. 遍历 `recipes.json` 中所有菜谱
2. 对每个菜谱名，搜索网络图片（使用 WebSearch + WebFetch）
3. 下载最佳匹配图片到 `recipe_images/` 目录
4. 生成 `_review.html` 检查页面，展示菜谱名 + 图片，供用户核对
5. 用户确认后，更新数据库中的 `image_path` 字段

### 后端改动

- `Recipe` 模型增加 `image_url` 字段
- `GET /static/recipe_images/{filename}` — 静态文件服务
- `_review.html`：独立 HTML 页面，展示所有菜谱+图片，支持标记"正确/错误"

### 注意事项

- 图片来源需注意版权，优先使用 CC 协议或公共领域图片
- 图片尺寸统一（建议 400x300）
- 搜索失败的菜谱标记为"待补充"

---

## 开发顺序与依赖关系

```
功能 1（时间筛选+星级）← 无依赖，立即开始
功能 2（用户登录）← 无依赖
功能 3（收藏系统）← 依赖功能 2
功能 4（营养报告）← 依赖功能 2，需要营养数据
功能 5（图片搜索）← 独立，可并行
```

每个功能完成后验证通过再进入下一个。
