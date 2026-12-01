"""枚举定义：与 MySQL ENUM 字段一一对应"""
import enum


class UserRole(str, enum.Enum):
    """后台用户角色"""
    ADMIN = "ADMIN"    # 管理员
    STAFF = "STAFF"    # 员工（前台）


class Gender(str, enum.Enum):
    """性别"""
    MALE = "MALE"
    FEMALE = "FEMALE"
    UNKNOWN = "UNKNOWN"


class MemberLevel(str, enum.Enum):
    """会员等级（与默认折扣率联动）"""
    NORMAL = "NORMAL"      # 普通 1.00
    SILVER = "SILVER"      # 银卡 0.90
    GOLD = "GOLD"          # 金卡 0.80
    DIAMOND = "DIAMOND"    # 钻石 0.70


class ServiceCategory(str, enum.Enum):
    """服务项目分类"""
    CUT = "剪发"
    PERM = "烫发"
    DYE = "染发"
    CARE = "护理"
    WASH = "洗吹"


class OnOffStatus(str, enum.Enum):
    """上下架状态（服务项目）"""
    ON = "ON"
    OFF = "OFF"


class ActiveStatus(str, enum.Enum):
    """在职/可用状态（发型师、工位）"""
    ACTIVE = "ACTIVE"
    INACTIVE = "INACTIVE"


class TechnicianLevel(str, enum.Enum):
    """发型师职称"""
    DIRECTOR = "总监"
    CHIEF = "首席"
    SENIOR = "高级"
    ASSISTANT = "助理"


class ScheduleStatus(str, enum.Enum):
    """排班状态"""
    WORKING = "WORKING"    # 上班
    OFF = "OFF"            # 休息


class AppointmentStatus(str, enum.Enum):
    """预约状态机"""
    BOOKED = "BOOKED"              # 已预约
    RESCHEDULED = "RESCHEDULED"    # 已改期
    ARRIVED = "ARRIVED"            # 已到店
    SERVING = "SERVING"            # 服务中
    COMPLETED = "COMPLETED"        # 已完成（核销扣款）
    CANCELLED = "CANCELLED"        # 已取消
    NO_SHOW = "NO_SHOW"            # 爽约

    @classmethod
    def released_statuses(cls) -> tuple["AppointmentStatus", ...]:
        """处于这些状态的预约不占用发型师/工位时段"""
        return (cls.CANCELLED, cls.NO_SHOW)
