"""发型师排班表"""
from datetime import date, time

from sqlalchemy import Enum, ForeignKey, Index, Time, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.db.session import Base
from app.models.enums import ScheduleStatus


class TechnicianSchedule(Base):
    __tablename__ = "technician_schedules"
    __table_args__ = (
        # 同一发型师同一天只能有一条排班
        UniqueConstraint("technician_id", "work_date", name="uk_tech_date"),
        Index("idx_tech_date", "technician_id", "work_date"),
    )

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True, comment="主键")
    technician_id: Mapped[int] = mapped_column(
        ForeignKey("technicians.id"), nullable=False, comment="发型师"
    )
    work_date: Mapped[date] = mapped_column(nullable=False, comment="排班日期")
    start_time: Mapped[time] = mapped_column(Time, nullable=False, comment="当日上班时间")
    end_time: Mapped[time] = mapped_column(Time, nullable=False, comment="当日下班时间")
    status: Mapped[ScheduleStatus] = mapped_column(
        Enum(ScheduleStatus), nullable=False, default=ScheduleStatus.WORKING, comment="状态：上班/休息"
    )
