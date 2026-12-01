"""会员业务逻辑：CRUD 辅助 + 储值充值（version 乐观锁）"""
from decimal import Decimal

from sqlalchemy import update
from sqlalchemy.orm import Session

from app.core.exceptions import BizException
from app.models.enums import MemberLevel
from app.models.member import Member
from app.repositories import member_repo
from app.schemas.member import MemberCreate, RechargeResponse

# 会员等级 → 默认折扣率
LEVEL_DISCOUNT: dict[MemberLevel, Decimal] = {
    MemberLevel.NORMAL: Decimal("1.00"),
    MemberLevel.SILVER: Decimal("0.90"),
    MemberLevel.GOLD: Decimal("0.80"),
    MemberLevel.DIAMOND: Decimal("0.70"),
}

# 乐观锁冲突时的最大重试次数
MAX_RETRY = 3


def create_member(db: Session, payload: MemberCreate) -> Member:
    """新建会员：手机号查重，折扣率缺省时按等级取默认"""
    if member_repo.get_by_phone(db, payload.phone):
        raise BizException("该手机号已注册会员", code=40901, http_status=409)

    discount = payload.discount_rate or LEVEL_DISCOUNT[payload.level]
    member = Member(**payload.model_dump(exclude={"discount_rate"}), discount_rate=discount)
    member_repo.create(db, member)
    db.commit()
    db.refresh(member)
    return member


def recharge(db: Session, member_id: int, amount: Decimal) -> RechargeResponse:
    """
    会员储值充值：version 乐观锁更新余额。

    流程：读当前 (balance, version) → 条件更新 WHERE id AND version=旧值 →
    影响行数为 0 说明期间被其他事务修改，重读重试；超过 MAX_RETRY 次报冲突。
    条件与计算在单条 UPDATE 中原子完成，数据库行锁保证并发安全。
    """
    for _attempt in range(MAX_RETRY):
        member = member_repo.get_by_id(db, member_id)
        if member is None:
            raise BizException("会员不存在", code=40401, http_status=404)

        old_version = member.version
        new_balance = member.balance + amount

        result = db.execute(
            update(Member)
            .where(Member.id == member_id, Member.version == old_version)
            .values(balance=new_balance, version=old_version + 1)
        )
        if result.rowcount == 1:
            # 更新成功：提交事务并返回最新状态
            db.commit()
            return RechargeResponse(
                member_id=member_id, balance=new_balance, version=old_version + 1
            )
        # 版本已被他人改动：回滚后重读重试
        db.rollback()

    raise BizException("充值冲突：该会员数据正被其他操作修改，请重试", code=40902, http_status=409)
