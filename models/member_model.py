from dataclasses import dataclass
from typing import Optional
from models.base_model import BaseModel

@dataclass
class FamilyMember(BaseModel):
    """家庭成员数据模型"""
    
    name: str = ""
    age: Optional[int] = None
    gender: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[str] = None
    notes: Optional[str] = None
    
    @property
    def display_name(self) -> str:
        """显示名称"""
        if self.gender and self.age:
            return f"{self.name} ({self.gender}, {self.age}岁)"
        return self.name
    
    @classmethod
    def from_dict(cls, data: dict):
        """从字典创建实例"""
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
