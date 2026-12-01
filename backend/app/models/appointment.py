"""预约表（核心业务表，含冲突查询索引与乐观锁）"""
from datetime import datetime

from sqlalchemy import DateTime, Enum, ForeignKey, Index, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.session import Base
from app.models.enums import AppointmentStatus


class Appointment(Base):
    __tablename__ = "appointments"
    __table_args__ = (
        # 冲突查询索引：按资源 + 时间段过滤
        # 冲突判断条件：existing.start_time < :new_end AND existing.end_time > :new_start
        #               AND status NOT IN ('CANCELLED','NO_SHOW')
        Index("idx_tech_time", "technician_id", "start_time", "end_time"),
        Index("idx_ws_time", "workstation_id", "start_time", "end_time"),
        Index("idx_member_time", "member_id", "start_time"),
    )

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True, comment="主键")
    member_id: Mapped[int] = mapped_column(ForeignKey("members.id"), nullable=False, comment="会员")
    technician_id: Mapped[int] = mapped_column(
        ForeignKey("technicians.id"), nullable=False, comment="发型师"
    )
    workstation_id: Mapped[int] = mapped_column(
        ForeignKey("workstations.id"), nullable=False, comment="工位"
    )
    service_item_id: Mapped[int] = mapped_column(
        ForeignKey("service_items.id"), nullable=False, comment="服务项目"
    )
    start_time: Mapped[datetime] = mapped_column(DateTime, nullable=False, comment="预约开始时间")
    end_time: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, comment="预约结束时间（start + 服务时长）"
    )
    status: Mapped[AppointmentStatus] = mapped_column(
        Enum(AppointmentStatus),
        nullable=False,
        default=AppointmentStatus.BOOKED,
        comment="预约状态",
    )
    version: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, comment="乐观锁版本号（状态流转防并发覆盖）"
    )
    remark: Mapped[str | None] = mapped_column(String(500), nullable=True, comment="备注")
    created_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=func.now(), comment="创建时间"
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=func.now(), onupdate=func.now(), comment="更新时间"
    )
