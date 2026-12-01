"""服务项目相关 schema"""
from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, Field

from app.models.enums import OnOffStatus, ServiceCategory


class ServiceItemCreate(BaseModel):
    """新建服务项目"""
    name: str = Field(min_length=1, max_length=64)
    category: ServiceCategory
    duration_minutes: int = Field(gt=0, le=1440, description="服务时长（分钟）")
    price: Decimal = Field(ge=Decimal("0"), description="标准价")
    member_price: Decimal = Field(ge=Decimal("0"), description="会员价")
    status: OnOffStatus = OnOffStatus.ON


class ServiceItemUpdate(BaseModel):
    """更新服务项目（全部可选）"""
    name: str | None = Field(default=None, min_length=1, max_length=64)
    category: ServiceCategory | None = None
    duration_minutes: int | None = Field(default=None, gt=0, le=1440)
    price: Decimal | None = Field(default=None, ge=Decimal("0"))
    member_price: Decimal | None = Field(default=None, ge=Decimal("0"))
    status: OnOffStatus | None = None


class ServiceItemOut(BaseModel):
    """服务项目输出"""
    id: int
    name: str
    category: ServiceCategory
    duration_minutes: int
    price: Decimal
    member_price: Decimal
    status: OnOffStatus
    created_at: datetime

    model_config = {"from_attributes": True}
