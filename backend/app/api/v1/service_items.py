"""服务项目路由：CRUD + 分类筛选"""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import CurrentUser, get_current_user, require_admin
from app.core.exceptions import BizException
from app.core.response import success
from app.db.session import get_db
from app.models.enums import ServiceCategory
from app.models.service_item import ServiceItem
from app.repositories import service_item_repo
from app.schemas.common import PageResult
from app.schemas.service_item import ServiceItemCreate, ServiceItemOut, ServiceItemUpdate

router = APIRouter(prefix="/service-items", tags=["服务项目管理"])


@router.get("", summary="项目列表（分页 + 分类筛选）")
def list_items(
    category: ServiceCategory | None = Query(default=None, description="按分类筛选"),
    page: int = Query(default=1, ge=1),
    size: int = Query(default=10, ge=1, le=100),
    db: Session = Depends(get_db),
    _: CurrentUser = Depends(get_current_user),
):
    items, total = service_item_repo.list_items(db, category, page, size)
    result = PageResult[ServiceItemOut](
        items=[ServiceItemOut.model_validate(i) for i in items],
        total=total, page=page, size=size,
    )
    return success(result.model_dump(mode="json"))


@router.post("", summary="新建项目", status_code=201)
def create_item(
    payload: ServiceItemCreate,
    db: Session = Depends(get_db),
    _: CurrentUser = Depends(get_current_user),
):
    item = ServiceItem(**payload.model_dump())
    service_item_repo.create(db, item)
    db.commit()
    db.refresh(item)
    return success(ServiceItemOut.model_validate(item).model_dump(mode="json"), message="创建成功")


@router.get("/{item_id}", summary="项目详情")
def get_item(
    item_id: int,
    db: Session = Depends(get_db),
    _: CurrentUser = Depends(get_current_user),
):
    item = service_item_repo.get_by_id(db, item_id)
    if item is None:
        raise BizException("服务项目不存在", code=40402, http_status=404)
    return success(ServiceItemOut.model_validate(item).model_dump(mode="json"))


@router.put("/{item_id}", summary="更新项目")
def update_item(
    item_id: int,
    payload: ServiceItemUpdate,
    db: Session = Depends(get_db),
    _: CurrentUser = Depends(get_current_user),
):
    item = service_item_repo.get_by_id(db, item_id)
    if item is None:
        raise BizException("服务项目不存在", code=40402, http_status=404)

    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(item, field, value)
    service_item_repo.update(db, item)
    db.commit()
    db.refresh(item)
    return success(ServiceItemOut.model_validate(item).model_dump(mode="json"), message="更新成功")


@router.delete("/{item_id}", summary="删除项目（仅管理员）")
def delete_item(
    item_id: int,
    db: Session = Depends(get_db),
    _: CurrentUser = Depends(require_admin),
):
    item = service_item_repo.get_by_id(db, item_id)
    if item is None:
        raise BizException("服务项目不存在", code=40402, http_status=404)
    db.delete(item)
    db.commit()
    return success(message="删除成功")
