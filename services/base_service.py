from typing import List, Optional, TypeVar, Generic, Dict, Any
from abc import ABC, abstractmethod
from database.db_manager import DatabaseManager

T = TypeVar('T')

class BaseService(ABC, Generic[T]):
    """基础服务类"""
    
    def __init__(self, db_manager: DatabaseManager):
        self.db_manager = db_manager
    
    @abstractmethod
    def _to_model(self, data: Dict[str, Any]) -> T:
        """将数据库数据转换为模型对象"""
        pass
    
    @abstractmethod
    def _to_dict(self, model: T) -> Dict[str, Any]:
        """将模型对象转换为数据库字典"""
        pass
    
    def get_all(self) -> List[T]:
        """获取所有记录"""
        pass
    
    def get_by_id(self, entity_id: int) -> Optional[T]:
        """根据ID获取记录"""
        pass
    
    def create(self, model: T) -> int:
        """创建新记录"""
        pass
    
    def update(self, model: T) -> bool:
        """更新记录"""
        pass
    
    def delete(self, entity_id: int) -> bool:
        """删除记录"""
        pass
