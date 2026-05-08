"""知食方舟 — FastAPI 后端入口"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from database import engine, SessionLocal, Base
from init_db import init_db

# 导入所有模型（确保表被创建）
import models

# 导入路由
from routers import recipe, recommendation, shopping, fridge, user, tips

app = FastAPI(
    title="知食方舟 API",
    description="每日推荐菜谱小程序后端",
    version="1.0.0"
)

# CORS 中间件（允许所有来源，测试用）
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 注册路由
app.include_router(recipe.router)
app.include_router(recommendation.router)
app.include_router(shopping.router)
app.include_router(fridge.router)
app.include_router(user.router)
app.include_router(tips.router)


@app.on_event("startup")
def startup():
    """启动时创建表并初始化数据"""
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        init_db(db)
    finally:
        db.close()


@app.get("/")
def root():
    return {"message": "知食方舟 API 运行中", "docs": "/docs"}


@app.get("/api/health")
def health():
    return {"status": "ok"}
