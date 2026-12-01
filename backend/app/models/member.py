"""会员表（等级折扣 + 储值余额）"""
from datetime import datetime
from decimal import Decimal

from sqlalchemy import CheckConstraint, DateTime, Enum, Integer, Numeric, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.session import Base
from app.models.enums import Gender, MemberLevel


class Member(Base):
    __tablename__ = "members"
    # 余额不允许为负，数据库最后一道防线
    __table_args__ = (CheckConstraint("balance >= 0", name="chk_balance_nonneg"),)

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True, comment="主键")
    name: Mapped[str] = mapped_column(String(32), nullable=False, comment="会员姓名")
    phone: Mapped[str] = mapped_column(String(20), unique=True, nullable=False, comment="手机号")
    gender: Mapped[Gender] = mapped_column(
        Enum(Gender), nullable=False, default=Gender.UNKNOWN, comment="性别"
    )
    level: Mapped[MemberLevel] = mapped_column(
        Enum(MemberLevel), nullable=False, default=MemberLevel.NORMAL, comment="会员等级"
    )
    discount_rate: Mapped[Decimal] = mapped_column(
        Numeric(3, 2), nullable=False, default=Decimal("1.00"), comment="折扣率（0.80=八折）"
    )
    balance: Mapped[Decimal] = mapped_column(
        Numeric(10, 2), nullable=False, default=Decimal("0.00"), comment="储值余额（元）"
    )
    version: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, comment="乐观锁版本号（余额变动时 +1）"
    )
    remark: Mapped[str | None] = mapped_column(String(500), nullable=True, comment="备注")
    created_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=func.now(), comment="创建时间"
    )
