# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

"知食方舟" (Knowledge Food Ark) — a WeChat mini-program that solves "what to eat today" and "what to buy" for families. Features smart daily recipe recommendations, fridge management, shopping list generation, weekly meal planning, and nutrition tracking.

## Tech Stack

| Layer | Technology | Notes |
|-------|-----------|-------|
| Frontend | WeChat Mini Program (native) | 4 tabs: Home, Recipes, Assistant, Profile |
| Backend | Python + FastAPI | RESTful API with Swagger auto-docs |
| Database | MySQL 8.0 + Redis | MySQL for business data, Redis for caching |
| Data Source | HowToCook (GitHub) | ~500+ recipes, parse Markdown → structured JSON |
| File Storage | Tencent Cloud COS | Images and documents |

## Project Structure (Planned)

```
miniprogram/                    # WeChat Mini Program frontend
├── app.js / app.json / app.wxss
├── utils/                      # api.js (request wrapper), config.js, util.js
├── components/                 # recipe-card, search-bar, tab-bar
├── pages/
│   ├── index/                  # Home - daily recommendations
│   ├── recipe-list/            # Browse & search recipes
│   ├── recipe-detail/          # Recipe detail page
│   ├── recommend/              # Smart recommendations
│   ├── fridge/                 # Fridge ingredient management
│   ├── shopping/               # Shopping list
│   ├── profile/                # User center
│   ├── weekly-plan/            # Weekly meal plan
│   └── knowledge/              # Diet knowledge base
└── static/images/

zhishifangzhou/                 # Python FastAPI backend
├── main.py                     # App entry point
├── config.py                   # Configuration
├── database.py                 # DB connection (SQLAlchemy)
├── models/                     # SQLAlchemy ORM models
├── schemas/                    # Pydantic request/response models
├── routers/                    # API routes (recipe, recommendation, ingredient, user, shopping, knowledge)
├── services/                   # Business logic (recipe_service, recommendation_service, etc.)
└── utils/                      # synonym_matcher, nutrition_calculator
```

## Development Rounds (10-round plan)

The project follows a staged development approach documented in `第三部分：AI 分轮开发提示词（Prompts）.txt`:

- **Round 0**: Data preprocessing — parse HowToCook Markdown → structured JSON (recipes.json, ingredients_stats.json, synonyms.json)
- **Round 1**: Database schema design & data import
- **Round 2**: Backend API framework (FastAPI) — recipe CRUD, search, ingredient matching
- **Round 3**: Recommendation engine — daily recommendations, fridge-based suggestions, weekly planning
- **Round 4**: Shopping list generation & fridge management services
- **Round 5**: Frontend — home page, recipe list, recipe detail
- **Round 6**: Frontend — smart recommendation, fridge management, shopping list pages
- **Round 7**: Frontend — weekly plan, nutrition report, knowledge base pages
- **Round 8**: Frontend — profile page & global polish (error handling, caching, animations)
- **Round 9**: Integration testing, deployment, documentation

Each round has specific verification criteria — do not proceed to the next round until current round's criteria pass.

## Key Design Decisions

- **Recommendation algorithm**: Rule-based engine initially (not ML). Priority: allergy filter → crowd filter → dedup (7-day window) → nutrition balance → season bonus → taste preference bonus → diversity control
- **Synonym matching**: Critical infrastructure. "番茄"="西红柿", "土豆"="马铃薯" etc. Stored in `ingredient_synonyms` table and `synonyms.json`
- **API response format**: Unified `{"code": 0, "message": "success", "data": {...}}`
- **Design style**: Warm, fresh, appetizing. Primary colors: #FF6B35 (orange), #FFF8F0 (cream), #3D2B1F (dark brown). Rounded card style with subtle shadows.
- **Nutrition data reference**: 《中国食物成分表》(China Food Composition Tables)

## Key Data Files (to be generated in Round 0)

- `recipes.json` — structured recipe data (~500+ entries)
- `ingredients_stats.json` — ingredient statistics
- `synonyms.json` — ingredient synonym mappings (50+ groups minimum)

## Common Commands

```bash
# Backend
cd zhishifangzhou
pip install -r requirements.txt
uvicorn main:app --reload          # Start dev server, Swagger at :8000/docs
pytest                             # Run tests

# Frontend
# Open miniprogram/ in WeChat DevTools
```
