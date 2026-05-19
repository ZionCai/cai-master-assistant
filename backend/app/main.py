import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.config import settings
from app.database import init_db
from app.api.search import router as search_router
from app.api.download import router as download_router
from app.api.review import router as review_router
from app.api.ppt import router as ppt_router
from app.api.upload import router as upload_router

logging.basicConfig(
    level=getattr(logging, settings.log_level.upper(), logging.INFO),
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("正在初始化数据库...")
    await init_db()
    logger.info("数据库初始化完成")
    yield
    logger.info("应用关闭")


app = FastAPI(
    title="菜大师学术助手",
    description="面向科研人员的学术论文检索、综述与PPT生成平台",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(search_router, prefix="/api")
app.include_router(download_router, prefix="/api")
app.include_router(review_router, prefix="/api")
app.include_router(ppt_router, prefix="/api")
app.include_router(upload_router, prefix="/api")


@app.get("/api/health")
async def health_check():
    return {"status": "ok", "service": "菜大师学术助手"}
