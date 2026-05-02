from typing import List, Optional, Dict, Any
from datetime import date, datetime, timedelta
from services.base_service import BaseService
from models.medication_record_model import MedicationRecord
from database.db_manager import DatabaseManager


class MedicationRecordService(BaseService[MedicationRecord]):
    """用药记录服务类"""
    
    def __init__(self, db_manager: DatabaseManager):
        super().__init__(db_manager)
    
    def _to_model(self, data: Dict[str, Any]) -> MedicationRecord:
        """将数据库数据转换为模型对象"""
        return MedicationRecord.from_dict(data)
    
    def _to_dict(self, model: MedicationRecord) -> Dict[str, Any]:
        """将模型对象转换为数据库字典"""
        data = model.to_dict()
        # 处理时间字段
        for field in ['taken_at']:
            if field in data and data[field]:
                if isinstance(data[field], datetime):
                    data[field] = data[field].isoformat()
        # 处理布尔字段
        for field in ['is_skipped', 'is_late']:
            if field in data:
                data[field] = 1 if data[field] else 0
        return data
    
    def get_history(self, member_id: int = None, limit: int = 100) -> List[MedicationRecord]:
        """获取用药历史记录"""
        raw_data = self.db_manager.get_medication_history(member_id, limit)
        return [self._to_model(item) for item in raw_data]
    
    def get_by_id(self, record_id: int) -> Optional[MedicationRecord]:
        """根据ID获取记录（继承基类方法）"""
        # 基类方法需要实现，这里简单返回None
        return None
    
    def create(self, record: MedicationRecord) -> int:
        """创建新用药记录"""
        data = self._to_dict(record)
        return self.db_manager.add_medication_record(data)
    
    def create_from_dict(self, data: Dict[str, Any]) -> int:
        """从字典创建用药记录"""
        return self.db_manager.add_medication_record(data)
    
    def record_dose(self, member_id: int, medicine_id: int, plan_id: int = None,
                   dosage: int = 1, unit: str = "片", is_skipped: bool = False,
                   is_late: bool = False, notes: str = None) -> int:
        """记录一次服药"""
        record_data = {
            'member_id': member_id,
            'medicine_id': medicine_id,
            'plan_id': plan_id,
            'dosage_taken': dosage,
            'dosage_unit': unit,
            'is_skipped': 1 if is_skipped else 0,
            'is_late': 1 if is_late else 0,
            'notes': notes
        }
        return self.create_from_dict(record_data)
    
    def get_daily_records(self, target_date: date = None) -> List[MedicationRecord]:
        """获取指定日期的用药记录"""
        if target_date is None:
            target_date = date.today()
        
        date_str = target_date.isoformat()
        all_records = self.get_history(limit=1000)
        
        # 筛选指定日期的记录
        daily_records = []
        for record in all_records:
            if record.taken_at:
                if isinstance(record.taken_at, datetime):
                    record_date = record.taken_at.date()
                else:
                    # 尝试解析字符串
                    try:
                        record_date = datetime.fromisoformat(str(record.taken_at).replace(' ', 'T')).date()
                    except:
                        continue
                
                if record_date == target_date:
                    daily_records.append(record)
        
        return daily_records
    
    def get_weekly_records(self, start_date: date = None) -> List[MedicationRecord]:
        """获取一周的用药记录"""
        if start_date is None:
            today = date.today()
            start_date = today - timedelta(days=today.weekday())
        
        end_date = start_date + timedelta(days=6)
        all_records = self.get_history(limit=2000)
        
        weekly_records = []
        for record in all_records:
            if record.taken_at:
                try:
                    if isinstance(record.taken_at, datetime):
                        record_date = record.taken_at.date()
                    else:
                        record_date = datetime.fromisoformat(str(record.taken_at).replace(' ', 'T')).date()
                    
                    if start_date <= record_date <= end_date:
                        weekly_records.append(record)
                except:
                    continue
        
        return weekly_records
    
    def calculate_compliance_rate(self, records: List[MedicationRecord]) -> float:
        """计算依从率"""
        if not records:
            return 100.0
        
        total = len(records)
        skipped = sum(1 for r in records if r.is_skipped)
        on_time = total - skipped
        
        return (on_time / total * 100) if total > 0 else 100.0
    
    def get_dashboard_stats(self) -> Dict[str, Any]:
        """获取仪表盘统计数据"""
        today = date.today()
        today_records = self.get_daily_records(today)
        
        total = len(today_records)
        skipped = sum(1 for r in today_records if r.is_skipped)
        late = sum(1 for r in today_records if r.is_late)
        on_time = total - skipped - late
        
        compliance_rate = self.calculate_compliance_rate(today_records)
        
        return {
            'today_total': total,
            'today_on_time': on_time,
            'today_late': late,
            'today_skipped': skipped,
            'compliance_rate': round(compliance_rate, 1),
            'today_records': today_records
        }
