"""发型师路由：CRUD + 排班管理"""
from datetime import date

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import CurrentUser, get_current_user, require_admin
from app.core.exceptions import BizException
from app.core.response import success
from app.db.session import get_db
from app.models.schedule import TechnicianSchedule
from app.models.technician import Technician
from app.repositories import technician_repo
from app.schemas.common import PageResult
from app.schemas.technician import (
    ScheduleCreate,
    ScheduleOut,
    ScheduleUpdate,
    TechnicianCreate,
    TechnicianOut,
    TechnicianUpdate,
)

router = APIRouter(prefix="/technicians", tags=["发型师管理"])


# ===== 发型师 CRUD =====

@router.get("", summary="发型师列表（分页 + 关键词）")
def list_technicians(
    keyword: str | None = Query(default=None, description="关键词：匹配姓名或手机号"),
    page: int = Query(default=1, ge=1),
    size: int = Query(default=10, ge=1, le=100),
    db: Session = Depends(get_db),
    _: CurrentUser = Depends(get_current_user),
):
    items, total = technician_repo.list_technicians(db, keyword, page, size)
    result = PageResult[TechnicianOut](
        items=[TechnicianOut.model_validate(t) for t in items],
        total=total, page=page, size=size,
    )
    return success(result.model_dump(mode="json"))


@router.post("", summary="新建发型师", status_code=201)
def create_technician(
    payload: TechnicianCreate,
    db: Session = Depends(get_db),
    _: CurrentUser = Depends(get_current_user),
):
    if technician_repo.get_by_phone(db, payload.phone):
        raise BizException("该手机号已存在", code=40903, http_status=409)
    technician = Technician(**payload.model_dump())
    technician_repo.create(db, technician)
    db.commit()
    db.refresh(technician)
    return success(TechnicianOut.model_validate(technician).model_dump(mode="json"), message="创建成功")


@router.get("/{technician_id}", summary="发型师详情")
def get_technician(
    technician_id: int,
    db: Session = Depends(get_db),
    _: CurrentUser = Depends(get_current_user),
):
    technician = technician_repo.get_by_id(db, technician_id)
    if technician is None:
        raise BizException("发型师不存在", code=40403, http_status=404)
    return success(TechnicianOut.model_validate(technician).model_dump(mode="json"))


@router.put("/{technician_id}", summary="更新发型师")
def update_technician(
    technician_id: int,
    payload: TechnicianUpdate,
    db: Session = Depends(get_db),
    _: CurrentUser = Depends(get_current_user),
):
    technician = technician_repo.get_by_id(db, technician_id)
    if technician is None:
        raise BizException("发型师不存在", code=40403, http_status=404)

    # 乐观锁：更新时版本号 +1，防止并发覆盖
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(technician, field, value)
    technician.version += 1
    db.commit()
    db.refresh(technician)
    return success(TechnicianOut.model_validate(technician).model_dump(mode="json"), message="更新成功")


@router.delete("/{technician_id}", summary="删除发型师（仅管理员）")
def delete_technician(
    technician_id: int,
    db: Session = Depends(get_db),
    _: CurrentUser = Depends(require_admin),
):
    technician = technician_repo.get_by_id(db, technician_id)
    if technician is None:
        raise BizException("发型师不存在", code=40403, http_status=404)
    db.delete(technician)
    db.commit()
    return success(message="删除成功")


# ===== 排班管理 =====

@router.get("/{technician_id}/schedules", summary="排班列表（可按日期范围过滤）")
def list_schedules(
    technician_id: int,
    date_from: date | None = Query(default=None, description="开始日期 YYYY-MM-DD"),
    date_to: date | None = Query(default=None, description="结束日期 YYYY-MM-DD"),
    db: Session = Depends(get_db),
    _: CurrentUser = Depends(get_current_user),
):
    if technician_repo.get_by_id(db, technician_id) is None:
        raise BizException("发型师不存在", code=40403, http_status=404)
    schedules = technician_repo.list_schedules(db, technician_id, date_from, date_to)
    return success([ScheduleOut.model_validate(s).model_dump(mode="json") for s in schedules])


@router.post("/{technician_id}/schedules", summary="新建排班", status_code=201)
def create_schedule(
    technician_id: int,
    payload: ScheduleCreate,
    db: Session = Depends(get_db),
    _: CurrentUser = Depends(get_current_user),
):
    if technician_repo.get_by_id(db, technician_id) is None:
        raise BizException("发型师不存在", code=40403, http_status=404)
    # 唯一约束 uk_tech_date：同一天不能重复排班，提前给出友好提示
    if technician_repo.get_schedule_by_date(db, technician_id, payload.work_date):
        raise BizException("该日期已有排班", code=40904, http_status=409)
    if payload.end_time <= payload.start_time:
        raise BizException("下班时间必须晚于上班时间", code=40001)

    schedule = TechnicianSchedule(technician_id=technician_id, **payload.model_dump())
    technician_repo.create_schedule(db, schedule)
    db.commit()
    db.refresh(schedule)
    return success(ScheduleOut.model_validate(schedule).model_dump(mode="json"), message="创建成功")


@router.put("/{technician_id}/schedules/{schedule_id}", summary="更新排班")
def update_schedule(
    technician_id: int,
    schedule_id: int,
    payload: ScheduleUpdate,
    db: Session = Depends(get_db),
    _: CurrentUser = Depends(get_current_user),
):
    schedule = technician_repo.get_schedule_by_id(db, schedule_id)
    if schedule is None or schedule.technician_id != technician_id:
        raise BizException("排班不存在", code=40404, http_status=404)

    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(schedule, field, value)
    if schedule.end_time <= schedule.start_time:
        raise BizException("下班时间必须晚于上班时间", code=40001)

    db.commit()
    db.refresh(schedule)
    return success(ScheduleOut.model_validate(schedule).model_dump(mode="json"), message="更新成功")


@router.delete("/{technician_id}/schedules/{schedule_id}", summary="删除排班（仅管理员）")
def delete_schedule(
    technician_id: int,
    schedule_id: int,
    db: Session = Depends(get_db),
    _: CurrentUser = Depends(require_admin),
):
    schedule = technician_repo.get_schedule_by_id(db, schedule_id)
    if schedule is None or schedule.technician_id != technician_id:
        raise BizException("排班不存在", code=40404, http_status=404)
    db.delete(schedule)
    db.commit()
    return success(message="删除成功")
