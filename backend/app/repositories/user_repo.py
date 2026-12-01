"""后台用户数据访问层"""
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.user import User


def get_by_username(db: Session, username: str) -> User | None:
    """按登录账号查询用户"""
    return db.execute(select(User).where(User.username == username)).scalar_one_or_none()
