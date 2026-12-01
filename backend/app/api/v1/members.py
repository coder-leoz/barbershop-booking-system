"""会员路由：CRUD + 分页搜索 + 储值充值"""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import CurrentUser, get_current_user, require_admin
from app.core.exceptions import BizException
from app.core.response import success
from app.db.session import get_db
from app.repositories import member_repo
from app.schemas.common import PageParams, PageResult
from app.schemas.member import (
    MemberCreate,
    MemberOut,
    MemberUpdate,
    RechargeRequest,
)
from app.services import member_service

router = APIRouter(prefix="/members", tags=["会员管理"])


@router.get("", summary="会员列表（分页 + 关键词）")
def list_members(
    keyword: str | None = Query(default=None, description="关键词：匹配姓名或手机号"),
    page: int = Query(default=1, ge=1),
    size: int = Query(default=10, ge=1, le=100),
    db: Session = Depends(get_db),
    _: CurrentUser = Depends(get_current_user),
):
    items, total = member_repo.list_members(db, keyword, page, size)
    result = PageResult[MemberOut](
        items=[MemberOut.model_validate(m) for m in items],
        total=total, page=page, size=size,
    )
    return success(result.model_dump(mode="json"))


@router.post("", summary="新建会员", status_code=201)
def create_member(
    payload: MemberCreate,
    db: Session = Depends(get_db),
    _: CurrentUser = Depends(get_current_user),
):
    member = member_service.create_member(db, payload)
    return success(MemberOut.model_validate(member).model_dump(mode="json"), message="创建成功")


@router.get("/{member_id}", summary="会员详情")
def get_member(
    member_id: int,
    db: Session = Depends(get_db),
    _: CurrentUser = Depends(get_current_user),
):
    member = member_repo.get_by_id(db, member_id)
    if member is None:
        raise BizException("会员不存在", code=40401, http_status=404)
    return success(MemberOut.model_validate(member).model_dump(mode="json"))


@router.put("/{member_id}", summary="更新会员")
def update_member(
    member_id: int,
    payload: MemberUpdate,
    db: Session = Depends(get_db),
    _: CurrentUser = Depends(get_current_user),
):
    member = member_repo.get_by_id(db, member_id)
    if member is None:
        raise BizException("会员不存在", code=40401, http_status=404)

    # 手机号变更时查重
    if payload.phone and payload.phone != member.phone:
        if member_repo.get_by_phone(db, payload.phone):
            raise BizException("该手机号已被其他会员使用", code=40901, http_status=409)

    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(member, field, value)
    member_repo.update(db, member)
    db.commit()
    db.refresh(member)
    return success(MemberOut.model_validate(member).model_dump(mode="json"), message="更新成功")


@router.delete("/{member_id}", summary="删除会员（仅管理员）")
def delete_member(
    member_id: int,
    db: Session = Depends(get_db),
    _: CurrentUser = Depends(require_admin),
):
    member = member_repo.get_by_id(db, member_id)
    if member is None:
        raise BizException("会员不存在", code=40401, http_status=404)
    db.delete(member)
    db.commit()
    return success(message="删除成功")


@router.post("/{member_id}/recharge", summary="储值充值（version 乐观锁）")
def recharge(
    member_id: int,
    payload: RechargeRequest,
    db: Session = Depends(get_db),
    _: CurrentUser = Depends(get_current_user),
):
    result = member_service.recharge(db, member_id, payload.amount)
    return success(result.model_dump(mode="json"), message="充值成功")
