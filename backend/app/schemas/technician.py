"""发型师与排班相关 schema"""
from datetime import date, datetime, time

from pydantic import BaseModel, Field

from app.models.enums import ActiveStatus, ScheduleStatus, TechnicianLevel


class TechnicianCreate(BaseModel):
    """新建发型师"""
    name: str = Field(min_length=1, max_length=32)
    phone: str = Field(pattern=r"^1\d{10}$")
    level: TechnicianLevel = TechnicianLevel.SENIOR
    status: ActiveStatus = ActiveStatus.ACTIVE


class TechnicianUpdate(BaseModel):
    """更新发型师（全部可选）"""
    name: str | None = Field(default=None, min_length=1, max_length=32)
    phone: str | None = Field(default=None, pattern=r"^1\d{10}$")
    level: TechnicianLevel | None = None
    status: ActiveStatus | None = None


class TechnicianOut(BaseModel):
    """发型师输出"""
    id: int
    name: str
    phone: str
    level: TechnicianLevel
    status: ActiveStatus
    version: int
    created_at: datetime

    model_config = {"from_attributes": True}


class ScheduleCreate(BaseModel):
    """新建排班（同一发型师同一天唯一）"""
    work_date: date
    start_time: time
    end_time: time
    status: ScheduleStatus = ScheduleStatus.WORKING


class ScheduleUpdate(BaseModel):
    """更新排班（全部可选）"""
    work_date: date | None = None
    start_time: time | None = None
    end_time: time | None = None
    status: ScheduleStatus | None = None


class ScheduleOut(BaseModel):
    """排班输出"""
    id: int
    technician_id: int
    work_date: date
    start_time: time
    end_time: time
    status: ScheduleStatus

    model_config = {"from_attributes": True}
