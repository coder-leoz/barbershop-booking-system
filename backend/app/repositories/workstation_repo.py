"""工位数据访问层"""
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.workstation import Workstation


def get_by_id(db: Session, workstation_id: int) -> Workstation | None:
    """按主键查询工位"""
    return db.get(Workstation, workstation_id)


def get_by_name(db: Session, name: str) -> Workstation | None:
    """按工位编号查询（用于创建前查重）"""
    return db.execute(select(Workstation).where(Workstation.name == name)).scalar_one_or_none()


def list_workstations(
    db: Session, page: int, size: int
) -> tuple[list[Workstation], int]:
    """分页查询工位"""
    total = db.execute(select(func.count(Workstation.id))).scalar_one()
    items = db.execute(
        select(Workstation).order_by(Workstation.id).offset((page - 1) * size).limit(size)
    ).scalars().all()
    return list(items), total


def create(db: Session, workstation: Workstation) -> Workstation:
    """新增工位"""
    db.add(workstation)
    db.flush()
    return workstation
