"""会员相关 schema"""
from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, Field

from app.models.enums import Gender, MemberLevel


class MemberCreate(BaseModel):
    """新建会员（折扣率可不传，自动按等级取默认值）"""
    name: str = Field(min_length=1, max_length=32)
    phone: str = Field(pattern=r"^1\d{10}$", description="11 位手机号")
    gender: Gender = Gender.UNKNOWN
    level: MemberLevel = MemberLevel.NORMAL
    discount_rate: Decimal | None = Field(default=None, ge=Decimal("0.01"), le=Decimal("1.00"))
    balance: Decimal = Field(default=Decimal("0.00"), ge=Decimal("0"), description="初始储值")
    remark: str | None = Field(default=None, max_length=500)


class MemberUpdate(BaseModel):
    """更新会员（全部可选，只更新传入字段）"""
    name: str | None = Field(default=None, min_length=1, max_length=32)
    phone: str | None = Field(default=None, pattern=r"^1\d{10}$")
    gender: Gender | None = None
    level: MemberLevel | None = None
    discount_rate: Decimal | None = Field(default=None, ge=Decimal("0.01"), le=Decimal("1.00"))
    remark: str | None = Field(default=None, max_length=500)


class MemberOut(BaseModel):
    """会员输出"""
    id: int
    name: str
    phone: str
    gender: Gender
    level: MemberLevel
    discount_rate: Decimal
    balance: Decimal
    version: int
    remark: str | None
    created_at: datetime

    model_config = {"from_attributes": True}


class RechargeRequest(BaseModel):
    """储值充值请求"""
    amount: Decimal = Field(gt=Decimal("0"), le=Decimal("99999.99"), description="充值金额（元）")


class RechargeResponse(BaseModel):
    """充值响应：返回最新余额与版本号"""
    member_id: int
    balance: Decimal
    version: int
