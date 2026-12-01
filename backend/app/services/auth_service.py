"""认证业务逻辑"""
from sqlalchemy.orm import Session

from app.core.exceptions import BizException
from app.core.security import create_access_token, verify_password
from app.repositories import user_repo
from app.schemas.auth import LoginResponse, LoginUserInfo


def login(db: Session, username: str, password: str) -> LoginResponse:
    """登录：校验账号密码，签发 JWT"""
    user = user_repo.get_by_username(db, username)
    # 账号不存在与密码错误返回同一提示，避免泄露账号是否存在
    if user is None or not verify_password(password, user.password_hash):
        raise BizException("账号或密码错误", code=40100, http_status=401)

    token = create_access_token(user_id=user.id, username=user.username, role=user.role.value)
    return LoginResponse(
        access_token=token,
        user=LoginUserInfo(id=user.id, username=user.username, role=user.role.value),
    )
