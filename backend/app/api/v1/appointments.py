"""预约路由：创建 / 改期 / 取消 / 到店 / 完成扣款 / 分页查询 / 日历"""
from datetime import date, datetime

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import CurrentUser, get_current_user
from app.core.exceptions import BizException
from app.core.response import success
from app.db.session import get_db
from app.models.enums import AppointmentStatus
from app.repositories import appointment_repo
from app.schemas.appointment import (
    AppointmentCreate,
    AppointmentOut,
    CalendarItem,
    RescheduleRequest,
)
from app.schemas.common import PageResult
from app.services import appointment_service

router = APIRouter(prefix="/appointments", tags=["预约管理"])


def _out(appt) -> dict:
    """ORM → 输出字典"""
    return AppointmentOut.model_validate(appt).model_dump(mode="json")


@router.post("", summary="创建预约（事务内含排班/冲突校验）", status_code=201)
def create_appointment(
    payload: AppointmentCreate,
    db: Session = Depends(get_db),
    _: CurrentUser = Depends(get_current_user),
):
    appt = appointment_service.create_appointment(db, payload)
    return success(_out(appt), message="预约成功")


@router.put("/{appointment_id}/reschedule", summary="改期（乐观锁）")
def reschedule(
    appointment_id: int,
    payload: RescheduleRequest,
    db: Session = Depends(get_db),
    _: CurrentUser = Depends(get_current_user),
):
    appt = appointment_service.reschedule(db, appointment_id, payload.start_time)
    return success(_out(appt), message="改期成功")


@router.put("/{appointment_id}/cancel", summary="取消预约（乐观锁）")
def cancel(
    appointment_id: int,
    db: Session = Depends(get_db),
    _: CurrentUser = Depends(get_current_user),
):
    appt = appointment_service.cancel(db, appointment_id)
    return success(_out(appt), message="取消成功")


@router.put("/{appointment_id}/arrive", summary="到店登记（乐观锁）")
def arrive(
    appointment_id: int,
    db: Session = Depends(get_db),
    _: CurrentUser = Depends(get_current_user),
):
    appt = appointment_service.arrive(db, appointment_id)
    return success(_out(appt), message="已登记到店")


@router.put("/{appointment_id}/complete", summary="完成服务并扣款")
def complete(
    appointment_id: int,
    db: Session = Depends(get_db),
    _: CurrentUser = Depends(get_current_user),
):
    result = appointment_service.complete(db, appointment_id)
    return success(result.model_dump(mode="json"), message="已完成并扣款")


@router.get("", summary="预约分页查询（日期范围/发型师/会员/状态）")
def list_appointments(
    date_from: datetime | None = Query(default=None, description="开始时间"),
    date_to: datetime | None = Query(default=None, description="结束时间（不含）"),
    technician_id: int | None = Query(default=None),
    member_id: int | None = Query(default=None),
    status: AppointmentStatus | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    size: int = Query(default=10, ge=1, le=100),
    db: Session = Depends(get_db),
    _: CurrentUser = Depends(get_current_user),
):
    items, total = appointment_repo.list_appointments(
        db, date_from, date_to, technician_id, member_id, status, page, size
    )
    result = PageResult[AppointmentOut](
        items=[AppointmentOut.model_validate(a) for a in items],
        total=total, page=page, size=size,
    )
    return success(result.model_dump(mode="json"))


@router.get("/calendar", summary="预约日历（某天全部预约，含资源名称）")
def calendar(
    date: date = Query(description="日期 YYYY-MM-DD"),
    db: Session = Depends(get_db),
    _: CurrentUser = Depends(get_current_user),
):
    rows = appointment_repo.list_calendar(db, date)
    items = []
    for appt, member_name, tech_name, ws_name, service_name in rows:
        items.append(CalendarItem(
            id=appt.id,
            member_id=appt.member_id,
            member_name=member_name,
            technician_id=appt.technician_id,
            technician_name=tech_name,
            workstation_id=appt.workstation_id,
            workstation_name=ws_name,
            service_item_id=appt.service_item_id,
            service_name=service_name,
            start_time=appt.start_time,
            end_time=appt.end_time,
            status=appt.status,
        ).model_dump(mode="json"))
    return success({"date": date.isoformat(), "items": items})
