from dataclasses import dataclass
from datetime import datetime, time
from typing import Optional
from models.base_model import BaseModel

@dataclass
class Reminder(BaseModel):
    """提醒配置数据模型"""
    
    plan_id: int = 0
    remind_time: Optional[str] = None  # 格式: "HH:MM"
    is_enabled: bool = True
    last_reminded_at: Optional[datetime] = None
    sound_enabled: bool = True
    popup_enabled: bool = True
    
    # 关联数据
    member_id: Optional[int] = None
    medicine_id: Optional[int] = None
    member_name: Optional[str] = None
    medicine_name: Optional[str] = None
    dosage_per_time: Optional[int] = None
    dosage_unit: str = "片"
    
    @property
    def time_object(self) -> Optional[time]:
        """提醒时间对象"""
        if not self.remind_time:
            return None
        try:
            from datetime import datetime
            return datetime.strptime(self.remind_time, "%H:%M").time()
        except:
            return None
    
    @property
    def display_time(self) -> str:
        """显示时间"""
        return self.remind_time or "未设置"
    
    @classmethod
    def from_dict(cls, data: dict):
        """从字典创建实例"""
        # 处理时间字段
        for field_name in ['last_reminded_at', 'created_at', 'updated_at']:
            if field_name in data and data[field_name]:
                try:
                    if isinstance(data[field_name], str):
                        from datetime import datetime
                        data[field_name] = datetime.fromisoformat(str(data[field_name]).replace(' ', 'T'))
                except:
                    data[field_name] = None
        
        # 处理布尔字段
        for field_name in ['is_enabled', 'sound_enabled', 'popup_enabled']:
            if field_name in data:
                data[field_name] = bool(data[field_name])
        
        return cls(**data)
