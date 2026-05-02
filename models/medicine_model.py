from dataclasses import dataclass, field
from datetime import date
from typing import Optional
from models.base_model import BaseModel

@dataclass
class Medicine(BaseModel):
    """药品数据模型"""
    
    name: str = ""
    generic_name: Optional[str] = None
    manufacturer: Optional[str] = None
    batch_number: Optional[str] = None
    expiry_date: Optional[date] = None
    dosage_form: Optional[str] = None
    specification: Optional[str] = None
    usage: Optional[str] = None
    dosage: Optional[str] = None
    indications: Optional[str] = None
    contraindications: Optional[str] = None
    precautions: Optional[str] = None
    storage_condition: Optional[str] = None
    current_quantity: int = 0
    minimum_quantity: int = 0
    image_path: Optional[str] = None
    barcode: Optional[str] = None
    notes: Optional[str] = None
    
    # 额外的计算属性
    @property
    def is_expiring_soon(self) -> bool:
        """是否即将过期（30天内）"""
        if not self.expiry_date:
            return False
        from utils.utils import get_days_until_expiry
        days = get_days_until_expiry(self.expiry_date)
        return days is not None and days <= 30
    
    @property
    def days_until_expiry(self) -> Optional[int]:
        """距离过期的天数"""
        if not self.expiry_date:
            return None
        from utils.utils import get_days_until_expiry
        return get_days_until_expiry(self.expiry_date)
    
    @property
    def is_low_stock(self) -> bool:
        """库存是否不足"""
        return self.current_quantity <= self.minimum_quantity
    
    @classmethod
    def from_dict(cls, data: dict):
        """从字典创建实例"""
        # 处理日期字段
        if 'expiry_date' in data and data['expiry_date']:
            from datetime import datetime
            expiry_str = str(data['expiry_date'])
            if ' ' in expiry_str:
                expiry_str = expiry_str.split(' ')[0]
            try:
                data['expiry_date'] = datetime.strptime(expiry_str, "%Y-%m-%d").date()
            except:
                data['expiry_date'] = None
        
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
