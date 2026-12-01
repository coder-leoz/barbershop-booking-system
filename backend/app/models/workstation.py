"""工位表（店内座位资源，如 A1、B2）"""
from sqlalchemy import Enum, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db.session import Base
from app.models.enums import ActiveStatus


class Workstation(Base):
    __tablename__ = "workstations"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True, comment="主键")
    name: Mapped[str] = mapped_column(String(16), unique=True, nullable=False, comment="工位编号")
    status: Mapped[ActiveStatus] = mapped_column(
        Enum(ActiveStatus), nullable=False, default=ActiveStatus.ACTIVE, comment="状态：可用/停用"
    )
