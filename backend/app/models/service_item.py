"""服务项目表（member_price 为会员价；烫染时长较长）"""
from datetime import datetime
from decimal import Decimal

from sqlalchemy import DateTime, Enum, Index, Integer, Numeric, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.session import Base
from app.models.enums import OnOffStatus, ServiceCategory


class ServiceItem(Base):
    __tablename__ = "service_items"
    __table_args__ = (
        Index("idx_category_status", "category", "status"),
    )

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True, comment="主键")
    name: Mapped[str] = mapped_column(String(64), nullable=False, comment="项目名称")
    category: Mapped[ServiceCategory] = mapped_column(
        # values_callable：让数据库存中文枚举值（如"剪发"），而不是成员名（CUT）
        Enum(ServiceCategory, values_callable=lambda e: [m.value for m in e]),
        nullable=False, comment="项目分类",
    )
    duration_minutes: Mapped[int] = mapped_column(
        Integer, nullable=False, comment="服务时长（分钟）"
    )
    price: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False, comment="标准价（元）")
    member_price: Mapped[Decimal] = mapped_column(
        Numeric(10, 2), nullable=False, comment="会员价（元，再乘等级折扣）"
    )
    status: Mapped[OnOffStatus] = mapped_column(
        Enum(OnOffStatus), nullable=False, default=OnOffStatus.ON, comment="状态：上架/下架"
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=func.now(), comment="创建时间"
    )
