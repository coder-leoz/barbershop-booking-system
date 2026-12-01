"""工位路由：CRUD"""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import CurrentUser, get_current_user, require_admin
from app.core.exceptions import BizException
from app.core.response import success
from app.db.session import get_db
from app.models.workstation import Workstation
from app.repositories import workstation_repo
from app.schemas.common import PageResult
from app.schemas.workstation import WorkstationCreate, WorkstationOut, WorkstationUpdate

router = APIRouter(prefix="/workstations", tags=["工位管理"])


@router.get("", summary="工位列表（分页）")
def list_workstations(
    page: int = Query(default=1, ge=1),
    size: int = Query(default=10, ge=1, le=100),
    db: Session = Depends(get_db),
    _: CurrentUser = Depends(get_current_user),
):
    items, total = workstation_repo.list_workstations(db, page, size)
    result = PageResult[WorkstationOut](
        items=[WorkstationOut.model_validate(w) for w in items],
        total=total, page=page, size=size,
    )
    return success(result.model_dump(mode="json"))


@router.post("", summary="新建工位", status_code=201)
def create_workstation(
    payload: WorkstationCreate,
    db: Session = Depends(get_db),
    _: CurrentUser = Depends(get_current_user),
):
    if workstation_repo.get_by_name(db, payload.name):
        raise BizException("工位编号已存在", code=40905, http_status=409)
    workstation = Workstation(**payload.model_dump())
    workstation_repo.create(db, workstation)
    db.commit()
    db.refresh(workstation)
    return success(WorkstationOut.model_validate(workstation).model_dump(mode="json"), message="创建成功")


@router.put("/{workstation_id}", summary="更新工位")
def update_workstation(
    workstation_id: int,
    payload: WorkstationUpdate,
    db: Session = Depends(get_db),
    _: CurrentUser = Depends(get_current_user),
):
    workstation = workstation_repo.get_by_id(db, workstation_id)
    if workstation is None:
        raise BizException("工位不存在", code=40405, http_status=404)

    # 改名时查重
    if payload.name and payload.name != workstation.name:
        if workstation_repo.get_by_name(db, payload.name):
            raise BizException("工位编号已存在", code=40905, http_status=409)

    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(workstation, field, value)
    db.commit()
    db.refresh(workstation)
    return success(WorkstationOut.model_validate(workstation).model_dump(mode="json"), message="更新成功")


@router.delete("/{workstation_id}", summary="删除工位（仅管理员）")
def delete_workstation(
    workstation_id: int,
    db: Session = Depends(get_db),
    _: CurrentUser = Depends(require_admin),
):
    workstation = workstation_repo.get_by_id(db, workstation_id)
    if workstation is None:
        raise BizException("工位不存在", code=40405, http_status=404)
    db.delete(workstation)
    db.commit()
    return success(message="删除成功")
