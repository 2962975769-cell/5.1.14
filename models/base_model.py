"""
基础数据模型模块
所有数据模型的基类，实现DataModelProtocol协议
"""
from dataclasses import dataclass, field
from datetime import date, datetime
from typing import Optional, Dict, Any, Union
import json

# 导入协议定义
from core.protocols import DataModelProtocol, DataDict


@dataclass
class BaseModel(DataModelProtocol):
    """
    基础数据模型类
    
    实现DataModelProtocol协议，确保所有数据模型都具备：
    - id属性（唯一标识）
    - to_dict方法（序列化为字典）
    - get方法（安全属性访问）
    - 下标访问支持（兼容字典访问方式）
    """
    
    id: Optional[int] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    
    def to_dict(self) -> DataDict:
        """
        转换为字典表示
        
        符合DataModelProtocol协议要求
        
        Returns:
            包含所有属性的字典，日期类型已转换为ISO格式字符串
        """
        result: DataDict = {}
        for key, value in self.__dict__.items():
            if isinstance(value, (date, datetime)):
                result[key] = value.isoformat()
            else:
                result[key] = value
        return result
    
    def get(self, key: str, default: Any = None) -> Any:
        """
        按键获取属性值（安全访问方式）
        
        符合DataModelProtocol协议要求
        
        Args:
            key: 属性名
            default: 当属性不存在时返回的默认值
        
        Returns:
            属性值或默认值
        """
        try:
            return getattr(self, key, default)
        except (AttributeError, TypeError):
            return default
    
    def __getitem__(self, key: str) -> Any:
        """
        支持下标访问（兼容字典访问方式）
        
        符合DataModelProtocol协议要求
        
        Args:
            key: 属性名
        
        Returns:
            属性值
        
        Raises:
            KeyError: 当属性不存在时
        """
        try:
            return getattr(self, key)
        except AttributeError:
            raise KeyError(key)
    
    def __contains__(self, key: str) -> bool:
        """
        支持in运算符检查属性是否存在
        
        符合DataModelProtocol协议要求
        
        Args:
            key: 属性名
        
        Returns:
            属性是否存在于模型中
        """
        return hasattr(self, key)
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'BaseModel':
        """
        从字典创建模型实例
        
        Args:
            data: 包含属性值的字典
        
        Returns:
            新的模型实例
        """
        return cls(**data)
    
    def to_json(self) -> str:
        """转换为JSON字符串"""
        return json.dumps(self.to_dict(), ensure_ascii=False, default=str)
    
    @classmethod
    def from_json(cls, json_str: str) -> 'BaseModel':
        """从JSON字符串创建实例"""
        data = json.loads(json_str)
        return cls.from_dict(data)
    
    def copy(self, **kwargs) -> 'BaseModel':
        """
        创建模型的副本，可选择性修改属性
        
        Args:
            **kwargs: 需要修改的属性键值对
        
        Returns:
            修改后的新模型实例
        """
        data = self.to_dict()
        data.update(kwargs)
        return self.from_dict(data)
