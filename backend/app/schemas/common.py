"""通用 schema：分页参数与分页结果"""
from typing import Generic, TypeVar

from pydantic import BaseModel, Field

T = TypeVar("T")


class PageParams(BaseModel):
    """分页查询参数（page 从 1 开始）"""
    page: int = Field(default=1, ge=1, description="页码")
    size: int = Field(default=10, ge=1, le=100, description="每页条数")


class PageResult(BaseModel, Generic[T]):
    """分页结果"""
    items: list[T]
    total: int
    page: int
    size: int
