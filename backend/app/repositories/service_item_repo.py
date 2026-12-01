"""服务项目数据访问层"""
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.enums import ServiceCategory
from app.models.service_item import ServiceItem


def get_by_id(db: Session, item_id: int) -> ServiceItem | None:
    """按主键查询项目"""
    return db.get(ServiceItem, item_id)


def list_items(
    db: Session, category: ServiceCategory | None, page: int, size: int
) -> tuple[list[ServiceItem], int]:
    """分页查询项目：支持按分类筛选"""
    stmt = select(ServiceItem)
    count_stmt = select(func.count(ServiceItem.id))

    if category:
        stmt = stmt.where(ServiceItem.category == category)
        count_stmt = count_stmt.where(ServiceItem.category == category)

    total = db.execute(count_stmt).scalar_one()
    items = db.execute(
        stmt.order_by(ServiceItem.id).offset((page - 1) * size).limit(size)
    ).scalars().all()
    return list(items), total


def create(db: Session, item: ServiceItem) -> ServiceItem:
    """新增项目"""
    db.add(item)
    db.flush()
    return item


def update(db: Session, item: ServiceItem) -> ServiceItem:
    """更新项目"""
    db.flush()
    return item
