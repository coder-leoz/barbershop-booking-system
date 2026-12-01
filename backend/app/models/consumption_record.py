"""消费/扣款记录表（余额变动审计，扣款同事务写入）"""
from datetime import datetime
from decimal import Decimal

from sqlalchemy import DateTime, ForeignKey, Index, Numeric
from sqlalchemy.orm import Mapped, mapped_column

from app.db.session import Base


class ConsumptionRecord(Base):
    __tablename__ = "consumption_records"
    __table_args__ = (
        Index("idx_member_time", "member_id", "created_at"),
        Index("idx_appointment", "appointment_id"),
    )

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True, comment="主键")
    appointment_id: Mapped[int | None] = mapped_column(
        ForeignKey("appointments.id"), nullable=True, comment="关联预约，线下直接消费可为空"
    )
    member_id: Mapped[int] = mapped_column(ForeignKey("members.id"), nullable=False, comment="会员")
    amount: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False, comment="扣款金额（元）")
    balance_before: Mapped[Decimal] = mapped_column(
        Numeric(10, 2), nullable=False, comment="扣款前余额"
    )
    balance_after: Mapped[Decimal] = mapped_column(
        Numeric(10, 2), nullable=False, comment="扣款后余额"
    )
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, comment="创建时间")
