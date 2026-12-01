"""
并发控制集成测试（需要 MySQL，依赖 InnoDB 行锁与事务）

测试 1：20 个并发请求抢同一发型师同一时段 → 断言仅 1 个成功，其余 409
测试 2：同一会员并发扣款 → 断言余额不为负、成功扣款次数与余额变化一致
"""
import threading
from collections import Counter
from decimal import Decimal

from app.core.exceptions import BizException
from app.models.member import Member
from app.schemas.appointment import AppointmentCreate
from app.services import appointment_service

THREADS = 20


def _run_concurrently(fn, n=THREADS):
    """用 barrier 让 n 个线程尽量同时起跑，收集每个线程的执行结果"""
    barrier = threading.Barrier(n)
    results = [None] * n

    def worker(i):
        barrier.wait()          # 所有线程就位后同时放行，最大化并发冲突
        results[i] = fn(i)

    threads = [threading.Thread(target=worker, args=(i,)) for i in range(n)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    return results


class TestTechnicianSlotConcurrency:
    """同一发型师同一时段并发抢约"""

    def test_only_one_succeeds(self, base_data, session_factory):
        def attempt(_i):
            db = session_factory()
            try:
                payload = AppointmentCreate(
                    member_id=base_data["member_id"],
                    technician_id=base_data["technician_id"],
                    workstation_id=base_data["workstation_id"],
                    service_item_id=base_data["service_item_id"],
                    start_time=base_data["start_time"],
                )
                appointment_service.create_appointment(db, payload)
                return "ok"
            except BizException as exc:
                return exc.code          # 40910 = 时段冲突
            finally:
                db.close()

        results = _run_concurrently(attempt)
        counter = Counter(results)

        # 核心断言：恰好 1 个成功，其余 19 个全部因时段冲突（40910）失败
        assert counter["ok"] == 1, f"应有且仅有 1 个预约成功，实际：{dict(counter)}"
        assert counter.get(40910, 0) == THREADS - 1
        # 没有任何线程返回非业务异常（结果只有 "ok" 或业务错误码）
        assert all(r == "ok" or isinstance(r, int) for r in results)

    def test_workstation_slot_concurrency(self, base_data, session_factory):
        """同一工位同一时段（不同发型师不可行——单发型师场景下用同工位验证）"""
        def attempt(_i):
            db = session_factory()
            try:
                payload = AppointmentCreate(
                    member_id=base_data["member_id"],
                    technician_id=base_data["technician_id"],
                    workstation_id=base_data["workstation_id"],
                    service_item_id=base_data["service_item_id"],
                    start_time=base_data["start_time"],
                )
                appointment_service.create_appointment(db, payload)
                return "ok"
            except BizException as exc:
                return exc.code
            finally:
                db.close()

        results = _run_concurrently(attempt)
        assert Counter(results)["ok"] == 1


class TestBalanceDeductConcurrency:
    """同一会员并发扣款：余额 100，20 个线程各扣 30 → 最多成功 3 次，余额 >= 0"""

    def test_balance_never_negative(self, base_data, session_factory):
        member_id = base_data["member_id"]
        amount = Decimal("30.00")

        def deduct(_i):
            db = session_factory()
            try:
                appointment_service.deduct_balance(db, member_id, amount)
                db.commit()
                return "ok"
            except BizException as exc:
                db.rollback()
                return exc.code           # 40020 = 余额不足
            finally:
                db.close()

        results = _run_concurrently(deduct)
        counter = Counter(results)

        # 余额 100 / 每笔 30 → 恰好 3 笔成功（90 元），其余 17 笔报余额不足
        assert counter["ok"] == 3, f"应恰好 3 笔扣款成功，实际：{dict(counter)}"
        assert counter.get(40020, 0) == THREADS - 3

        # 最终余额校验：不为负，且 = 100 - 3×30 = 10
        db = session_factory()
        try:
            member = db.get(Member, member_id)
            assert member.balance >= 0, "余额不允许为负"
            assert member.balance == Decimal("10.00"), f"余额应为 10，实际 {member.balance}"
        finally:
            db.close()
