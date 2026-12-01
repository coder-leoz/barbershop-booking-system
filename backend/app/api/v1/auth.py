"""认证路由：登录"""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.response import success
from app.db.session import get_db
from app.schemas.auth import LoginRequest
from app.services import auth_service

router = APIRouter(prefix="/auth", tags=["认证"])


@router.post("/login", summary="后台登录，返回 JWT")
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    data = auth_service.login(db, payload.username, payload.password)
    return success(data.model_dump(), message="登录成功")
