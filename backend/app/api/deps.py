"""API 依赖注入：JWT 认证与角色鉴权"""
from dataclasses import dataclass

from fastapi import Depends, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.exceptions import BizException
from app.core.security import decode_access_token
from app.db.session import get_db
from app.models.enums import UserRole
from app.models.user import User

# Bearer Token 解析器（Swagger UI 中显示 Authorize 按钮）
bearer_scheme = HTTPBearer(auto_error=False)


@dataclass
class CurrentUser:
    """当前登录用户信息（从 JWT 解析）"""
    id: int
    username: str
    role: UserRole


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> CurrentUser:
    """认证依赖：解析 Bearer Token，返回当前用户；失败抛 401"""
    if credentials is None:
        raise BizException("未登录", code=40101, http_status=status.HTTP_401_UNAUTHORIZED)

    payload = decode_access_token(credentials.credentials)
    if payload is None:
        raise BizException("登录已过期或凭证无效", code=40102, http_status=status.HTTP_401_UNAUTHORIZED)

    # 确认用户仍然存在（防止删除用户后旧 Token 仍可用）
    user = db.get(User, int(payload["sub"]))
    if user is None:
        raise BizException("账号不存在", code=40103, http_status=status.HTTP_401_UNAUTHORIZED)

    return CurrentUser(id=user.id, username=user.username, role=user.role)


def require_admin(current: CurrentUser = Depends(get_current_user)) -> CurrentUser:
    """鉴权依赖：仅管理员可用（用于删除等敏感操作）"""
    if current.role != UserRole.ADMIN:
        raise BizException("需要管理员权限", code=40301, http_status=status.HTTP_403_FORBIDDEN)
    return current
