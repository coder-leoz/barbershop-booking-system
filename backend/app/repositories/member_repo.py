"""会员数据访问层"""
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.models.member import Member


def get_by_id(db: Session, member_id: int) -> Member | None:
    """按主键查询会员"""
    return db.get(Member, member_id)


def get_by_phone(db: Session, phone: str) -> Member | None:
    """按手机号查询会员（用于创建前查重）"""
    return db.execute(select(Member).where(Member.phone == phone)).scalar_one_or_none()


def list_members(
    db: Session, keyword: str | None, page: int, size: int
) -> tuple[list[Member], int]:
    """分页查询会员：keyword 匹配姓名或手机号（模糊）"""
    stmt = select(Member)
    count_stmt = select(func.count(Member.id))

    if keyword:
        # 姓名或手机号模糊匹配
        like = f"%{keyword}%"
        cond = or_(Member.name.like(like), Member.phone.like(like))
        stmt = stmt.where(cond)
        count_stmt = count_stmt.where(cond)

    total = db.execute(count_stmt).scalar_one()
    items = db.execute(
        stmt.order_by(Member.id.desc()).offset((page - 1) * size).limit(size)
    ).scalars().all()
    return list(items), total


def create(db: Session, member: Member) -> Member:
    """新增会员"""
    db.add(member)
    db.flush()      # 立即生成 id，由调用方控制事务提交
    return member


def update(db: Session, member: Member) -> Member:
    """更新会员（对象已在会话中被修改，flush 落库即可）"""
    db.flush()
    return member
