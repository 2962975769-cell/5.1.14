"""
服务工厂类 - 统一管理所有服务实例
"""
from typing import Dict, Any, Type
from database.db_manager import DatabaseManager
from services.medicine_service import MedicineService
from services.member_service import MemberService
from services.medication_plan_service import MedicationPlanService, ReminderService
from services.medication_record_service import MedicationRecordService
from services.report_service import ReportService


class ServiceFactory:
    """服务工厂类 - 单例模式管理所有服务"""
    
    _instance = None
    _services: Dict[str, Any] = {}
    
    def __new__(cls, *args, **kwargs):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    def __init__(self, db_manager: DatabaseManager = None):
        if not hasattr(self, '_initialized'):
            self._db_manager = db_manager
            self._initialized = True
    
    def set_db_manager(self, db_manager: DatabaseManager):
        """设置数据库管理器"""
        self._db_manager = db_manager
    
    def _get_or_create_service(self, service_class: Type, key: str):
        """获取或创建服务实例"""
        if key not in self._services:
            if self._db_manager is None:
                raise ValueError("DatabaseManager not initialized")
            self._services[key] = service_class(self._db_manager)
        return self._services[key]
    
    @property
    def medicine_service(self) -> MedicineService:
        """药品服务"""
        return self._get_or_create_service(MedicineService, 'medicine')
    
    @property
    def member_service(self) -> MemberService:
        """成员服务"""
        return self._get_or_create_service(MemberService, 'member')
    
    @property
    def plan_service(self) -> MedicationPlanService:
        """用药计划服务"""
        return self._get_or_create_service(MedicationPlanService, 'plan')
    
    @property
    def reminder_service(self) -> ReminderService:
        """提醒服务"""
        return self._get_or_create_service(ReminderService, 'reminder')
    
    @property
    def record_service(self) -> MedicationRecordService:
        """用药记录服务"""
        return self._get_or_create_service(MedicationRecordService, 'record')
    
    @property
    def report_service(self) -> ReportService:
        """报告服务"""
        return self._get_or_create_service(ReportService, 'report')
    
    def clear_cache(self):
        """清除所有服务缓存"""
        self._services.clear()


# 全局服务工厂实例
_service_factory: ServiceFactory = None

def init_service_factory(db_manager: DatabaseManager):
    """初始化全局服务工厂"""
    global _service_factory
    _service_factory = ServiceFactory(db_manager)

def get_service_factory() -> ServiceFactory:
    """获取全局服务工厂"""
    global _service_factory
    if _service_factory is None:
        raise ValueError("ServiceFactory not initialized. Call init_service_factory first.")
    return _service_factory
