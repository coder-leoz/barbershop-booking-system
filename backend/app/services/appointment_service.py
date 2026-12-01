"""
预约核心业务逻辑：创建 / 改期 / 取消 / 到店 / 完成扣款

并发控制三层设计（详见 docs/concurrency.md）：
1. 发型师时段 —— 事务内 SELECT ... FOR UPDATE 锁发型师行，再做区间重叠校验
2. 工位时段   —— 同上（固定加锁顺序：先发型师、后工位，避免死锁）
3. 会员余额   —— 完成扣款时 FOR UPDATE 锁会员行，余额不足直接拒绝
状态流转统一走 version 乐观锁，防止并发操作互相覆盖。
"""
from datetime import datetime, timedelta
from decimal import Decimal, ROUND_HALF_UP

from sqlalchemy import update
from sqlalchemy.orm import Session

from app.core.exceptions import BizException
from app.models.appointment import Appointment
from app.models.consumption_record import ConsumptionRecord
from app.models.enums import AppointmentStatus, OnOffStatus
from app.repositories import appointment_repo, member_repo, service_item_repo
from app.schemas.appointment import AppointmentCreate, CompleteResponse

# 可改期/取消的状态
_EDITABLE = (AppointmentStatus.BOOKED, AppointmentStatus.RESCHEDULED)
# 可完成（核销扣款）的状态
_COMPLETABLE = (AppointmentStatus.ARRIVED, AppointmentStatus.SERVING)


def _conflict(message: str) -> BizException:
    """时段冲突统一返回 409"""
    return BizException(message, code=40910, http_status=409)


def _optimistic_update(db: Session, appt_id: int, old_version: int, **values) -> None:
    """
    version 乐观锁更新：WHERE id AND version=旧值，命中则 version+1。
    影响行数为 0 说明记录已被并发修改，返回 409。
    """
    result = db.execute(
        update(Appointment)
        .where(Appointment.id == appt_id, Appointment.version == old_version)
        .values(**values, version=old_version + 1)
    )
    if result.rowcount != 1:
        db.rollback()
        raise BizException("预约已被修改，请刷新", code=40911, http_status=409)


def _check_schedule_and_conflicts(
    db: Session,
    member_id: int,
    technician_id: int,
    workstation_id: int,
    new_start: datetime,
    new_end: datetime,
    exclude_id: int | None = None,
) -> None:
    """
    事务内依次完成 a~e 五步校验（创建与改期共用）：
    a. 校验发型师当天排班覆盖预约时间段
    b. 校验会员该时段无其他预约
    c. FOR UPDATE 锁定发型师记录（防同一发型师并发超约）
    d. 区间条件检查发型师冲突
    e. FOR UPDATE 锁定工位记录，检查工位冲突
    """
    # a. 排班校验：必须存在当天"上班"排班，且预约时段完全落在排班时间内
    schedule = appointment_repo.get_working_schedule(db, technician_id, new_start.date())
    if schedule is None:
        raise BizException("该发型师当天未排班或已休息", code=40010)
    day = new_start.date()
    sched_start = datetime.combine(day, schedule.start_time)
    sched_end = datetime.combine(day, schedule.end_time)
    if new_start < sched_start or new_end > sched_end:
        raise BizException("预约时段超出发型师排班时间", code=40011)

    # b. 会员自身时段校验：同一会员同一时段不能有其他有效预约
    if appointment_repo.member_conflict_exists(db, member_id, new_start, new_end, exclude_id):
        raise _conflict("您在该时段已有其他预约")

    # c. 锁定发型师行：同一发型师的并发预约在此串行化
    technician = appointment_repo.lock_technician(db, technician_id)
    if technician is None:
        raise BizException("发型师不存在", code=40403, http_status=404)

    # d. 持锁状态下做区间重叠校验，查到的必然是最新已提交数据
    if appointment_repo.technician_conflict_exists(db, technician_id, new_start, new_end, exclude_id):
        raise _conflict("该发型师此时段已被预约")

    # e. 锁定工位行并做区间重叠校验（加锁顺序固定：先发型师后工位）
    workstation = appointment_repo.lock_workstation(db, workstation_id)
    if workstation is None:
        raise BizException("工位不存在", code=40405, http_status=404)
    if appointment_repo.workstation_conflict_exists(db, workstation_id, new_start, new_end, exclude_id):
        raise _conflict("该工位此时段已被占用")


def create_appointment(db: Session, payload: AppointmentCreate) -> Appointment:
    """
    创建预约（a~g 全程同一事务）：
    a~e 见 _check_schedule_and_conflicts；f. 插入预约记录；g. 冲突返回 409。
    """
    try:
        member = member_repo.get_by_id(db, payload.member_id)
        if member is None:
            raise BizException("会员不存在", code=40401, http_status=404)

        service = service_item_repo.get_by_id(db, payload.service_item_id)
        if service is None or service.status != OnOffStatus.ON:
            raise BizException("服务项目不存在或已下架", code=40402, http_status=404)

        new_start = payload.start_time
        new_end = new_start + timedelta(minutes=service.duration_minutes)

        _check_schedule_and_conflicts(
            db,
            member_id=payload.member_id,
            technician_id=payload.technician_id,
            workstation_id=payload.workstation_id,
            new_start=new_start,
            new_end=new_end,
        )

        # f. 无冲突：插入预约记录
        appointment = Appointment(
            member_id=payload.member_id,
            technician_id=payload.technician_id,
            workstation_id=payload.workstation_id,
            service_item_id=payload.service_item_id,
            start_time=new_start,
            end_time=new_end,
            status=AppointmentStatus.BOOKED,
            remark=payload.remark,
        )
        db.add(appointment)
        db.commit()
        db.refresh(appointment)
        return appointment
    except Exception:
        db.rollback()  # g. 任何校验失败/冲突：整体回滚
        raise


def reschedule(db: Session, appointment_id: int, new_start: datetime) -> Appointment:
    """改期：同事务内完成全套时段校验 + version 乐观锁更新"""
    try:
        appt = appointment_repo.get_by_id(db, appointment_id)
        if appt is None:
            raise BizException("预约不存在", code=40406, http_status=404)
        if appt.status not in _EDITABLE:
            raise BizException(f"当前状态（{appt.status.value}）不允许改期", code=40012)

        service = service_item_repo.get_by_id(db, appt.service_item_id)
        new_end = new_start + timedelta(minutes=service.duration_minutes)

        # 改期同样校验排班与冲突，exclude_id 排除预约自身
        _check_schedule_and_conflicts(
            db,
            member_id=appt.member_id,
            technician_id=appt.technician_id,
            workstation_id=appt.workstation_id,
            new_start=new_start,
            new_end=new_end,
            exclude_id=appt.id,
        )

        # 乐观锁更新：时间 + 状态改为 RESCHEDULED
        _optimistic_update(
            db, appt.id, appt.version,
            start_time=new_start, end_time=new_end,
            status=AppointmentStatus.RESCHEDULED,
        )
        db.commit()
        return appointment_repo.get_by_id(db, appointment_id)
    except Exception:
        db.rollback()
        raise


def cancel(db: Session, appointment_id: int) -> Appointment:
    """取消：仅 BOOKED / RESCHEDULED 可取消，乐观锁置为 CANCELLED（释放时段）"""
    appt = appointment_repo.get_by_id(db, appointment_id)
    if appt is None:
        raise BizException("预约不存在", code=40406, http_status=404)
    if appt.status not in _EDITABLE:
        raise BizException(f"当前状态（{appt.status.value}）不允许取消", code=40013)

    _optimistic_update(db, appt.id, appt.version, status=AppointmentStatus.CANCELLED)
    db.commit()
    return appointment_repo.get_by_id(db, appointment_id)


def arrive(db: Session, appointment_id: int) -> Appointment:
    """到店登记：BOOKED / RESCHEDULED → ARRIVED"""
    appt = appointment_repo.get_by_id(db, appointment_id)
    if appt is None:
        raise BizException("预约不存在", code=40406, http_status=404)
    if appt.status not in _EDITABLE:
        raise BizException(f"当前状态（{appt.status.value}）不允许到店登记", code=40014)

    _optimistic_update(db, appt.id, appt.version, status=AppointmentStatus.ARRIVED)
    db.commit()
    return appointment_repo.get_by_id(db, appointment_id)


def deduct_balance(
    db: Session, member_id: int, amount: Decimal, appointment_id: int | None = None
) -> tuple[Decimal, Decimal]:
    """
    扣减会员余额（悲观锁方案，完成扣款与并发测试共用）：
    1. SELECT ... FOR UPDATE 锁定会员行，同一会员的扣款串行化；
    2. 持锁读取余额，不足则拒绝（返回 400）；
    3. 扣减并写入 consumption_records 流水（记录变动前后余额）。
    返回 (balance_before, balance_after)。
    """
    member = appointment_repo.lock_member(db, member_id)
    if member is None:
        raise BizException("会员不存在", code=40401, http_status=404)

    if member.balance < amount:
        raise BizException("储值余额不足", code=40020)

    before = member.balance
    after = before - amount
    member.balance = after
    member.version += 1

    db.add(ConsumptionRecord(
        appointment_id=appointment_id,
        member_id=member_id,
        amount=amount,
        balance_before=before,
        balance_after=after,
        created_at=datetime.now(),
    ))
    return before, after


def complete(db: Session, appointment_id: int) -> CompleteResponse:
    """
    完成服务并扣款（全程同一事务）：
    1. 校验预约状态（ARRIVED / SERVING）；
    2. 按 会员价 × 会员等级折扣 计算实付金额；
    3. FOR UPDATE 锁会员行扣减余额、写消费流水；
    4. 乐观锁把预约置为 COMPLETED。
    """
    try:
        appt = appointment_repo.get_by_id(db, appointment_id)
        if appt is None:
            raise BizException("预约不存在", code=40406, http_status=404)
        if appt.status not in _COMPLETABLE:
            raise BizException(f"当前状态（{appt.status.value}）不允许完成核销", code=40015)

        service = service_item_repo.get_by_id(db, appt.service_item_id)
        member = member_repo.get_by_id(db, appt.member_id)

        # 实付金额 = 会员价 × 等级折扣，四舍五入到分
        amount = (service.member_price * member.discount_rate).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP
        )

        before, after = deduct_balance(db, appt.member_id, amount, appointment_id=appt.id)

        _optimistic_update(db, appt.id, appt.version, status=AppointmentStatus.COMPLETED)
        db.commit()
        return CompleteResponse(
            appointment_id=appt.id,
            status=AppointmentStatus.COMPLETED,
            amount=amount,
            balance_before=before,
            balance_after=after,
        )
    except Exception:
        db.rollback()
        raise
