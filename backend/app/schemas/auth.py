"""认证相关 schema"""
from pydantic import BaseModel, Field


class LoginRequest(BaseModel):
    """登录请求"""
    username: str = Field(min_length=1, max_length=32, description="登录账号")
    password: str = Field(min_length=1, max_length=64, description="明文密码")


class LoginUserInfo(BaseModel):
    """登录返回的用户信息"""
    id: int
    username: str
    role: str


class LoginResponse(BaseModel):
    """登录响应"""
    access_token: str
    token_type: str = "bearer"
    user: LoginUserInfo
