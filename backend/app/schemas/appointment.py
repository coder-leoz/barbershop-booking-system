"""预约相关 schema"""
from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, Field

from app.models.enums import AppointmentStatus


class AppointmentCreate(BaseModel):
    """创建预约请求"""
    member_id: int = Field(description="会员 id")
    technician_id: int = Field(description="发型师 id")
    workstation_id: int = Field(description="工位 id")
    service_item_id: int = Field(description="服务项目 id")
    start_time: datetime = Field(description="预约开始时间（对齐 30 分钟粒度）")
    remark: str | None = Field(default=None, max_length=500)


class RescheduleRequest(BaseModel):
    """改期请求：只需新的开始时间（服务时长沿用原预约）"""
    start_time: datetime = Field(description="新的开始时间")


class AppointmentOut(BaseModel):
    """预约输出"""
    id: int
    member_id: int
    technician_id: int
    workstation_id: int
    service_item_id: int
    start_time: datetime
    end_time: datetime
    status: AppointmentStatus
    version: int
    remark: str | None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class CalendarItem(BaseModel):
    """日历视图条目：预约 + 关联资源名称"""
    id: int
    member_id: int
    member_name: str
    technician_id: int
    technician_name: str
    workstation_id: int
    workstation_name: str
    service_item_id: int
    service_name: str
    start_time: datetime
    end_time: datetime
    status: AppointmentStatus


class CompleteResponse(BaseModel):
    """完成（核销）响应"""
    appointment_id: int
    status: AppointmentStatus
    amount: Decimal = Field(description="实扣金额（会员价 × 等级折扣）")
    balance_before: Decimal
    balance_after: Decimal
