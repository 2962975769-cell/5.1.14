from dataclasses import dataclass
from datetime import date
from typing import Optional
from models.base_model import BaseModel

@dataclass
class MedicationPlan(BaseModel):
    """用药计划数据模型"""
    
    member_id: int = 0
    medicine_id: int = 0
    dosage_per_time: Optional[int] = None
    dosage_unit: str = "片"
    times_per_day: Optional[int] = None
    time_advice: Optional[str] = None
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    is_active: bool = True
    remind_me: bool = True
    notes: Optional[str] = None
    
    # 关联数据（非数据库字段）
    member_name: Optional[str] = None
    medicine_name: Optional[str] = None
    medicine_info: Optional[dict] = None
    
    @property
    def display_dosage(self) -> str:
        """显示剂量"""
        if self.dosage_per_time and self.dosage_unit:
            return f"{self.dosage_per_time} {self.dosage_unit}"
        return "未设置"
    
    @property
    def display_frequency(self) -> str:
        """显示频率"""
        if self.times_per_day:
            return f"每日{self.times_per_day}次"
        return "未设置"
    
    @property
    def status_text(self) -> str:
        """状态文本"""
        return "进行中" if self.is_active else "已停用"
    
    @classmethod
    def from_dict(cls, data: dict):
        """从字典创建实例"""
        # 处理日期字段
        for field_name in ['start_date', 'end_date']:
            if field_name in data and data[field_name]:
                from datetime import datetime
                date_str = str(data[field_name])
                if ' ' in date_str:
                    date_str = date_str.split(' ')[0]
                try:
                    data[field_name] = datetime.strptime(date_str, "%Y-%m-%d").date()
                except:
                    data[field_name] = None
        
        # 处理布尔字段
        for field_name in ['is_active', 'remind_me']:
            if field_name in data:
                data[field_name] = bool(data[field_name])
        
        # 处理时间字段
        for field_name in ['created_at', 'updated_at']:
            if field_name in data and data[field_name]:
                try:
                    if isinstance(data[field_name], str):
                        from datetime import datetime
                        data[field_name] = datetime.fromisoformat(str(data[field_name]).replace(' ', 'T'))
                except:
                    data[field_name] = None
        
        return cls(**data)
