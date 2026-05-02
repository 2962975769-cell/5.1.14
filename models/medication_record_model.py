from dataclasses import dataclass
from datetime import datetime
from typing import Optional
from models.base_model import BaseModel

@dataclass
class MedicationRecord(BaseModel):
    """用药记录数据模型"""
    
    member_id: int = 0
    medicine_id: int = 0
    plan_id: Optional[int] = None
    dosage_taken: Optional[int] = None
    dosage_unit: str = "片"
    taken_at: Optional[datetime] = None
    is_skipped: bool = False
    is_late: bool = False
    notes: Optional[str] = None
    
    # 关联数据
    member_name: Optional[str] = None
    medicine_name: Optional[str] = None
    
    @property
    def display_dosage(self) -> str:
        """显示剂量"""
        if self.is_skipped:
            return "漏服"
        if self.dosage_taken and self.dosage_unit:
            return f"{self.dosage_taken} {self.dosage_unit}"
        return "未记录"
    
    @property
    def status_text(self) -> str:
        """状态文本"""
        if self.is_skipped:
            return "漏服"
        if self.is_late:
            return "晚服"
        return "按时"
    
    @classmethod
    def from_dict(cls, data: dict):
        """从字典创建实例"""
        # 处理时间字段
        for field_name in ['taken_at', 'created_at', 'updated_at']:
            if field_name in data and data[field_name]:
                try:
                    if isinstance(data[field_name], str):
                        data[field_name] = datetime.fromisoformat(str(data[field_name]).replace(' ', 'T'))
                except:
                    data[field_name] = None
        
        # 处理布尔字段
        for field_name in ['is_skipped', 'is_late']:
            if field_name in data:
                data[field_name] = bool(data[field_name])
        
        return cls(**data)
