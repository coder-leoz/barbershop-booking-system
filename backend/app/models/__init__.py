"""ORM 模型统一导出，便于 Base.metadata 收集全部表"""
from app.models.user import User
from app.models.member import Member
from app.models.service_item import ServiceItem
from app.models.technician import Technician
from app.models.schedule import TechnicianSchedule
from app.models.workstation import Workstation
from app.models.appointment import Appointment
from app.models.consumption_record import ConsumptionRecord

__all__ = [
    "User",
    "Member",
    "ServiceItem",
    "Technician",
    "TechnicianSchedule",
    "Workstation",
    "Appointment",
    "ConsumptionRecord",
]
