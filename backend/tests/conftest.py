"""
pytest 配置：并发测试需要真实的 MySQL（InnoDB 行锁、FOR UPDATE），
请先用 sql/init.sql 建好库，再执行：
    cd backend && pytest tests/ -v

可通过环境变量 TEST_DATABASE_URL 指向独立的测试库（推荐），例如：
    set TEST_DATABASE_URL=mysql+pymysql://root:123456@127.0.0.1:3306/barbershop_booking_test?charset=utf8mb4
"""
import os
from datetime import date, datetime, time
from decimal import Decimal

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

from app.core.config import settings
from app.db.session import Base
from app.models import (  # noqa: F401  确保全部表注册到 metadata
    Appointment, ConsumptionRecord, Member, ServiceItem, Technician,
    TechnicianSchedule, User, Workstation,
)
from app.models.enums import (
    ActiveStatus, Gender, MemberLevel, OnOffStatus, ScheduleStatus,
    ServiceCategory, TechnicianLevel,
)

# 测试库连接串：默认在正式库名后加 _test 后缀
TEST_DATABASE_URL = os.getenv(
    "TEST_DATABASE_URL",
    settings.database_url.replace(f"/{settings.DB_NAME}?", f"/{settings.DB_NAME}_test?"),
)

test_engine = create_engine(TEST_DATABASE_URL, pool_pre_ping=True)
TestSession = sessionmaker(bind=test_engine, autocommit=False, autoflush=False)


@pytest.fixture(scope="session", autouse=True)
def setup_database():
    """会话级：创建测试库与全部表，测试结束后清理"""
    # 用不带库名的连接建库
    server_url = TEST_DATABASE_URL.rsplit("/", 1)[0]
    db_name = TEST_DATABASE_URL.rsplit("/", 1)[1].split("?")[0]
    with create_engine(server_url).connect() as conn:
        conn.execute(text(
            f"CREATE DATABASE IF NOT EXISTS {db_name} "
            "DEFAULT CHARACTER SET utf8mb4 DEFAULT COLLATE utf8mb4_unicode_ci"
        ))
        conn.commit()

    Base.metadata.create_all(test_engine)
    yield
    Base.metadata.drop_all(test_engine)


@pytest.fixture()
def base_data():
    """
    用例级：准备一套干净的测试数据（会员/发型师/工位/项目/排班），
    每轮测试后清空业务表，保证用例互不影响。
    """
    db = TestSession()
    try:
        member = Member(
            name="并发测试会员", phone="13999990001", gender=Gender.MALE,
            level=MemberLevel.GOLD, discount_rate=Decimal("0.80"),
            balance=Decimal("100.00"),
        )
        technician = Technician(
            name="并发测试Tony", phone="13999990002",
            level=TechnicianLevel.DIRECTOR, status=ActiveStatus.ACTIVE,
        )
        workstation = Workstation(name="T1", status=ActiveStatus.ACTIVE)
        service = ServiceItem(
            name="并发测试剪发", category=ServiceCategory.CUT,
            duration_minutes=60, price=Decimal("88.00"),
            member_price=Decimal("68.00"), status=OnOffStatus.ON,
        )
        db.add_all([member, technician, workstation, service])
        db.flush()

        schedule = TechnicianSchedule(
            technician_id=technician.id, work_date=date(2026, 12, 1),
            start_time=time(9, 0), end_time=time(21, 0), status=ScheduleStatus.WORKING,
        )
        db.add(schedule)
        db.commit()

        yield {
            "member_id": member.id,
            "technician_id": technician.id,
            "workstation_id": workstation.id,
            "service_item_id": service.id,
            "start_time": datetime(2026, 12, 1, 10, 0, 0),  # 排班内固定时段
        }
    finally:
        # 清空业务表（TRUNCATE 重置自增，外键检查临时关闭）
        db.rollback()
        with test_engine.connect() as conn:
            conn.execute(text("SET FOREIGN_KEY_CHECKS = 0"))
            for table in ("consumption_records", "appointments",
                          "technician_schedules", "service_items",
                          "workstations", "technicians", "members"):
                conn.execute(text(f"TRUNCATE TABLE {table}"))
            conn.execute(text("SET FOREIGN_KEY_CHECKS = 1"))
            conn.commit()
        db.close()


@pytest.fixture()
def session_factory():
    """提供测试会话工厂（每个并发线程必须使用独立会话）"""
    return TestSession
