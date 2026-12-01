"""工位相关 schema"""
from pydantic import BaseModel, Field

from app.models.enums import ActiveStatus


class WorkstationCreate(BaseModel):
    """新建工位"""
    name: str = Field(min_length=1, max_length=16, description="工位编号，如 A1、B2")
    status: ActiveStatus = ActiveStatus.ACTIVE


class WorkstationUpdate(BaseModel):
    """更新工位（全部可选）"""
    name: str | None = Field(default=None, min_length=1, max_length=16)
    status: ActiveStatus | None = None


class WorkstationOut(BaseModel):
    """工位输出"""
    id: int
    name: str
    status: ActiveStatus

    model_config = {"from_attributes": True}
