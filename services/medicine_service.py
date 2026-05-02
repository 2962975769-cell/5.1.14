from typing import List, Optional, Dict, Any
from datetime import date
from services.base_service import BaseService
from models.medicine_model import Medicine
from database.db_manager import DatabaseManager


class MedicineService(BaseService[Medicine]):
    """药品服务类"""
    
    def __init__(self, db_manager: DatabaseManager):
        super().__init__(db_manager)
    
    def _to_model(self, data: Dict[str, Any]) -> Medicine:
        """将数据库数据转换为模型对象"""
        return Medicine.from_dict(data)
    
    def _to_dict(self, model: Medicine) -> Dict[str, Any]:
        """将模型对象转换为数据库字典"""
        data = model.to_dict()
        # 处理日期字段
        if 'expiry_date' in data and data['expiry_date']:
            if isinstance(data['expiry_date'], date):
                data['expiry_date'] = data['expiry_date'].isoformat()
        return data
    
    def get_all(self) -> List[Medicine]:
        """获取所有药品"""
        raw_data = self.db_manager.get_all_medicines()
        return [self._to_model(item) for item in raw_data]
    
    def get_by_id(self, medicine_id: int) -> Optional[Medicine]:
        """根据ID获取药品"""
        raw_data = self.db_manager.get_medicine(medicine_id)
        if raw_data:
            return self._to_model(raw_data)
        return None
    
    def search(self, keyword: str) -> List[Medicine]:
        """搜索药品"""
        raw_data = self.db_manager.search_medicines(keyword)
        return [self._to_model(item) for item in raw_data]
    
    def get_expiring_medicines(self, days: int = 30) -> List[Medicine]:
        """获取即将过期的药品"""
        raw_data = self.db_manager.get_expiring_medicines(days)
        return [self._to_model(item) for item in raw_data]
    
    def create(self, medicine: Medicine) -> int:
        """创建新药品"""
        data = self._to_dict(medicine)
        return self.db_manager.add_medicine(data)
    
    def create_from_dict(self, data: Dict[str, Any]) -> int:
        """从字典创建药品"""
        return self.db_manager.add_medicine(data)
    
    def update(self, medicine: Medicine) -> bool:
        """更新药品"""
        if not medicine.id:
            return False
        data = self._to_dict(medicine)
        return self.db_manager.update_medicine(medicine.id, data)
    
    def update_by_dict(self, medicine_id: int, data: Dict[str, Any]) -> bool:
        """使用字典更新药品"""
        return self.db_manager.update_medicine(medicine_id, data)
    
    def delete(self, medicine_id: int) -> bool:
        """删除药品"""
        return self.db_manager.delete_medicine(medicine_id)
    
    def update_quantity(self, medicine_id: int, quantity: int) -> bool:
        """更新药品库存数量"""
        medicine = self.get_by_id(medicine_id)
        if medicine:
            medicine.current_quantity = quantity
            return self.update(medicine)
        return False
    
    def get_dashboard_stats(self) -> Dict[str, Any]:
        """获取仪表盘统计数据"""
        all_meds = self.get_all()
        expiring_meds = self.get_expiring_medicines(30)
        
        total = len(all_meds)
        expiring_count = len(expiring_meds)
        low_stock_count = sum(1 for m in all_meds if m.is_low_stock)
        
        return {
            'total_count': total,
            'expiring_count': expiring_count,
            'low_stock_count': low_stock_count,
            'expiring_medicines': expiring_meds
        }
