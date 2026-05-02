from typing import List, Optional, Dict, Any
from datetime import date
from services.base_service import BaseService
from models.medication_plan_model import MedicationPlan
from models.reminder_model import Reminder
from database.db_manager import DatabaseManager


class MedicationPlanService(BaseService[MedicationPlan]):
    """用药计划服务类"""
    
    def __init__(self, db_manager: DatabaseManager):
        super().__init__(db_manager)
    
    def _to_model(self, data: Dict[str, Any]) -> MedicationPlan:
        """将数据库数据转换为模型对象"""
        return MedicationPlan.from_dict(data)
    
    def _to_dict(self, model: MedicationPlan) -> Dict[str, Any]:
        """将模型对象转换为数据库字典"""
        data = model.to_dict()
        # 处理日期字段
        for field in ['start_date', 'end_date']:
            if field in data and data[field]:
                if isinstance(data[field], date):
                    data[field] = data[field].isoformat()
        # 处理布尔字段
        for field in ['is_active', 'remind_me']:
            if field in data:
                data[field] = 1 if data[field] else 0
        return data
    
    def get_all_active(self, member_id: int = None) -> List[MedicationPlan]:
        """获取所有有效的用药计划"""
        raw_data = self.db_manager.get_active_plans(member_id)
        return [self._to_model(item) for item in raw_data]
    
    def get_by_id(self, plan_id: int) -> Optional[MedicationPlan]:
        """根据ID获取用药计划"""
        raw_data = self.db_manager.get_plan(plan_id)
        if raw_data:
            return self._to_model(raw_data)
        return None
    
    def create(self, plan: MedicationPlan, reminder_times: List[str] = None) -> int:
        """创建新用药计划及提醒"""
        data = self._to_dict(plan)
        plan_id = self.db_manager.add_medication_plan(data)
        
        if plan_id > 0 and plan.remind_me and reminder_times:
            # 创建提醒配置
            for time_str in reminder_times:
                reminder_data = {
                    'plan_id': plan_id,
                    'remind_time': time_str,
                    'is_enabled': 1,
                    'sound_enabled': 1,
                    'popup_enabled': 1
                }
                self.db_manager.add_reminder(reminder_data)
        
        return plan_id
    
    def create_from_dict(self, data: Dict[str, Any], reminder_times: List[str] = None) -> int:
        """从字典创建用药计划"""
        plan_id = self.db_manager.add_medication_plan(data)
        
        if plan_id > 0 and data.get('remind_me', 1) and reminder_times:
            for time_str in reminder_times:
                reminder_data = {
                    'plan_id': plan_id,
                    'remind_time': time_str,
                    'is_enabled': 1,
                    'sound_enabled': 1,
                    'popup_enabled': 1
                }
                self.db_manager.add_reminder(reminder_data)
        
        return plan_id
    
    def update(self, plan: MedicationPlan) -> bool:
        """更新用药计划"""
        if not plan.id:
            return False
        data = self._to_dict(plan)
        return self.db_manager.update_medication_plan(plan.id, data)
    
    def update_by_dict(self, plan_id: int, data: Dict[str, Any]) -> bool:
        """使用字典更新用药计划"""
        return self.db_manager.update_medication_plan(plan_id, data)
    
    def deactivate_plan(self, plan_id: int) -> bool:
        """停用用药计划"""
        plan = self.get_by_id(plan_id)
        if plan:
            plan.is_active = False
            return self.update(plan)
        return False
    
    def activate_plan(self, plan_id: int) -> bool:
        """启用用药计划"""
        plan = self.get_by_id(plan_id)
        if plan:
            plan.is_active = True
            return self.update(plan)
        return False
    
    def get_dashboard_stats(self) -> Dict[str, Any]:
        """获取仪表盘统计数据"""
        active_plans = self.get_all_active()
        
        return {
            'total_active_plans': len(active_plans),
            'active_plans': active_plans
        }
    
    def get_plans_for_member(self, member_id: int) -> List[MedicationPlan]:
        """获取指定成员的用药计划"""
        return self.get_all_active(member_id)


class ReminderService(BaseService[Reminder]):
    """提醒服务类"""
    
    def __init__(self, db_manager: DatabaseManager):
        super().__init__(db_manager)
    
    def _to_model(self, data: Dict[str, Any]) -> Reminder:
        """将数据库数据转换为模型对象"""
        return Reminder.from_dict(data)
    
    def _to_dict(self, model: Reminder) -> Dict[str, Any]:
        """将模型对象转换为数据库字典"""
        return model.to_dict()
    
    def get_all_enabled(self) -> List[Reminder]:
        """获取所有启用的提醒"""
        raw_data = self.db_manager.get_enabled_reminders()
        return [self._to_model(item) for item in raw_data]
    
    def create(self, reminder: Reminder) -> int:
        """创建新提醒"""
        data = self._to_dict(reminder)
        return self.db_manager.add_reminder(data)
    
    def update_reminded_time(self, reminder_id: int) -> bool:
        """更新提醒时间"""
        return self.db_manager.update_reminder_time(reminder_id)
