"""数据库引擎与会话工厂（SQLAlchemy 2.x 风格）"""
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from app.core.config import settings

# pool_pre_ping：自动检测连接存活，避免 MySQL 8 小时断连问题
engine = create_engine(settings.database_url, pool_pre_ping=True, pool_size=10)

# 每个请求一个独立会话
SessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False)


class Base(DeclarativeBase):
    """所有 ORM 模型的基类"""
    pass


def get_db():
    """FastAPI 依赖注入：提供数据库会话，请求结束自动关闭"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
