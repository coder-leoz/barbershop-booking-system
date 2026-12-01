"""发型师与排班数据访问层"""
from datetime import date

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.schedule import TechnicianSchedule
from app.models.technician import Technician


def get_by_id(db: Session, technician_id: int) -> Technician | None:
    """按主键查询发型师"""
    return db.get(Technician, technician_id)


def get_by_phone(db: Session, phone: str) -> Technician | None:
    """按手机号查询发型师（用于创建前查重）"""
    return db.execute(select(Technician).where(Technician.phone == phone)).scalar_one_or_none()


def list_technicians(
    db: Session, keyword: str | None, page: int, size: int
) -> tuple[list[Technician], int]:
    """分页查询发型师：keyword 匹配姓名或手机号"""
    stmt = select(Technician)
    count_stmt = select(func.count(Technician.id))

    if keyword:
        like = f"%{keyword}%"
        cond = Technician.name.like(like) | Technician.phone.like(like)
        stmt = stmt.where(cond)
        count_stmt = count_stmt.where(cond)

    total = db.execute(count_stmt).scalar_one()
    items = db.execute(
        stmt.order_by(Technician.id).offset((page - 1) * size).limit(size)
    ).scalars().all()
    return list(items), total


def create(db: Session, technician: Technician) -> Technician:
    """新增发型师"""
    db.add(technician)
    db.flush()
    return technician


# ===== 排班 =====

def list_schedules(
    db: Session, technician_id: int, date_from: date | None, date_to: date | None
) -> list[TechnicianSchedule]:
    """查询某发型师的排班列表（可按日期范围过滤）"""
    stmt = select(TechnicianSchedule).where(
        TechnicianSchedule.technician_id == technician_id
    )
    if date_from:
        stmt = stmt.where(TechnicianSchedule.work_date >= date_from)
    if date_to:
        stmt = stmt.where(TechnicianSchedule.work_date <= date_to)
    return list(db.execute(stmt.order_by(TechnicianSchedule.work_date)).scalars().all())


def get_schedule_by_id(db: Session, schedule_id: int) -> TechnicianSchedule | None:
    """按主键查询排班"""
    return db.get(TechnicianSchedule, schedule_id)


def get_schedule_by_date(
    db: Session, technician_id: int, work_date: date
) -> TechnicianSchedule | None:
    """按发型师 + 日期查询排班（唯一约束 uk_tech_date）"""
    return db.execute(
        select(TechnicianSchedule).where(
            TechnicianSchedule.technician_id == technician_id,
            TechnicianSchedule.work_date == work_date,
        )
    ).scalar_one_or_none()


def create_schedule(db: Session, schedule: TechnicianSchedule) -> TechnicianSchedule:
    """新增排班"""
    db.add(schedule)
    db.flush()
    return schedule
