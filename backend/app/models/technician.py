"""发型师表"""
from datetime import datetime

from sqlalchemy import DateTime, Enum, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.session import Base
from app.models.enums import ActiveStatus, TechnicianLevel


class Technician(Base):
    __tablename__ = "technicians"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True, comment="主键")
    name: Mapped[str] = mapped_column(String(32), nullable=False, comment="发型师姓名")
    phone: Mapped[str] = mapped_column(String(20), unique=True, nullable=False, comment="手机号")
    level: Mapped[TechnicianLevel] = mapped_column(
        # values_callable：让数据库存中文枚举值（如"总监"），而不是成员名（DIRECTOR）
        Enum(TechnicianLevel, values_callable=lambda e: [m.value for m in e]),
        nullable=False, default=TechnicianLevel.SENIOR, comment="职称等级",
    )
    status: Mapped[ActiveStatus] = mapped_column(
        Enum(ActiveStatus), nullable=False, default=ActiveStatus.ACTIVE, comment="状态：在职/停用"
    )
    version: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, comment="乐观锁版本号"
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=func.now(), comment="创建时间"
    )
