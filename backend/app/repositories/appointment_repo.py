"""预约数据访问层：冲突查询、资源行锁、日历查询"""
from datetime import date, datetime

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.appointment import Appointment
from app.models.enums import AppointmentStatus, ScheduleStatus
from app.models.member import Member
from app.models.schedule import TechnicianSchedule
from app.models.service_item import ServiceItem
from app.models.technician import Technician
from app.models.workstation import Workstation

# 释放时段的状态：这些状态的预约不参与冲突判断
RELEASED_STATUSES = (AppointmentStatus.CANCELLED, AppointmentStatus.NO_SHOW)


def get_by_id(db: Session, appointment_id: int) -> Appointment | None:
    """按主键查询预约"""
    return db.get(Appointment, appointment_id)


# ===== 资源行锁（悲观锁） =====

def lock_technician(db: Session, technician_id: int) -> Technician | None:
    """SELECT ... FOR UPDATE 锁定发型师记录，串行化同一发型师的预约操作"""
    return db.execute(
        select(Technician).where(Technician.id == technician_id).with_for_update()
    ).scalar_one_or_none()


def lock_workstation(db: Session, workstation_id: int) -> Workstation | None:
    """SELECT ... FOR UPDATE 锁定工位记录，串行化同一工位的预约操作"""
    return db.execute(
        select(Workstation).where(Workstation.id == workstation_id).with_for_update()
    ).scalar_one_or_none()


def lock_member(db: Session, member_id: int) -> Member | None:
    """SELECT ... FOR UPDATE 锁定会员记录，串行化余额扣减"""
    return db.execute(
        select(Member).where(Member.id == member_id).with_for_update()
    ).scalar_one_or_none()


# ===== 排班校验 =====

def get_working_schedule(
    db: Session, technician_id: int, work_date: date
) -> TechnicianSchedule | None:
    """查询发型师某天的有效排班（仅返回上班状态）"""
    return db.execute(
        select(TechnicianSchedule).where(
            TechnicianSchedule.technician_id == technician_id,
            TechnicianSchedule.work_date == work_date,
            TechnicianSchedule.status == ScheduleStatus.WORKING,
        )
    ).scalar_one_or_none()


# ===== 区间重叠冲突查询 =====

def _overlap_exists(
    db: Session,
    resource_column,
    resource_id: int,
    new_start: datetime,
    new_end: datetime,
    exclude_id: int | None = None,
) -> bool:
    """
    通用区间重叠判断：
        existing.start_time < new_end AND existing.end_time > new_start
        AND status NOT IN ('CANCELLED','NO_SHOW')
    exclude_id：改期时排除预约自身
    """
    stmt = select(Appointment.id).where(
        resource_column == resource_id,
        Appointment.start_time < new_end,
        Appointment.end_time > new_start,
        Appointment.status.notin_(RELEASED_STATUSES),
    )
    if exclude_id is not None:
        stmt = stmt.where(Appointment.id != exclude_id)
    return db.execute(stmt.limit(1)).scalar_one_or_none() is not None


def technician_conflict_exists(
    db: Session, technician_id: int, new_start: datetime, new_end: datetime,
    exclude_id: int | None = None,
) -> bool:
    """发型师时段冲突检查（走 idx_tech_time 索引）"""
    return _overlap_exists(
        db, Appointment.technician_id, technician_id, new_start, new_end, exclude_id
    )


def workstation_conflict_exists(
    db: Session, workstation_id: int, new_start: datetime, new_end: datetime,
    exclude_id: int | None = None,
) -> bool:
    """工位时段冲突检查（走 idx_ws_time 索引）"""
    return _overlap_exists(
        db, Appointment.workstation_id, workstation_id, new_start, new_end, exclude_id
    )


def member_conflict_exists(
    db: Session, member_id: int, new_start: datetime, new_end: datetime,
    exclude_id: int | None = None,
) -> bool:
    """会员同时段是否已有其他预约（业务校验，走 idx_member_time 索引）"""
    return _overlap_exists(
        db, Appointment.member_id, member_id, new_start, new_end, exclude_id
    )


# ===== 列表 / 日历查询 =====

def list_appointments(
    db: Session,
    date_from: datetime | None,
    date_to: datetime | None,
    technician_id: int | None,
    member_id: int | None,
    status: AppointmentStatus | None,
    page: int,
    size: int,
) -> tuple[list[Appointment], int]:
    """分页查询预约：支持日期范围、发型师、会员、状态组合过滤"""
    stmt = select(Appointment)
    count_stmt = select(func.count(Appointment.id))

    conditions = []
    if date_from:
        conditions.append(Appointment.start_time >= date_from)
    if date_to:
        conditions.append(Appointment.start_time < date_to)
    if technician_id:
        conditions.append(Appointment.technician_id == technician_id)
    if member_id:
        conditions.append(Appointment.member_id == member_id)
    if status:
        conditions.append(Appointment.status == status)

    if conditions:
        stmt = stmt.where(*conditions)
        count_stmt = count_stmt.where(*conditions)

    total = db.execute(count_stmt).scalar_one()
    items = db.execute(
        stmt.order_by(Appointment.start_time.desc())
        .offset((page - 1) * size)
        .limit(size)
    ).scalars().all()
    return list(items), total


def list_calendar(db: Session, day: date):
    """
    日历查询：某天的全部预约，并联表取出会员/发型师/工位/项目名称。
    返回 (Appointment, member_name, tech_name, ws_name, service_name) 元组列表。
    """
    day_start = datetime.combine(day, datetime.min.time())
    day_end = datetime.combine(day, datetime.max.time())

    stmt = (
        select(
            Appointment,
            Member.name.label("member_name"),
            Technician.name.label("technician_name"),
            Workstation.name.label("workstation_name"),
            ServiceItem.name.label("service_name"),
        )
        .join(Member, Appointment.member_id == Member.id)
        .join(Technician, Appointment.technician_id == Technician.id)
        .join(Workstation, Appointment.workstation_id == Workstation.id)
        .join(ServiceItem, Appointment.service_item_id == ServiceItem.id)
        .where(Appointment.start_time >= day_start, Appointment.start_time <= day_end)
        .order_by(Appointment.start_time, Appointment.technician_id)
    )
    return db.execute(stmt).all()
