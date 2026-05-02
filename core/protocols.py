"""
协议定义模块
定义核心接口和类型约束，确保静态类型检查的有效性
"""
from typing import (
    Protocol, runtime_checkable, Dict, Any, Optional, List, Union,
    TypeVar, Generic
)
from abc import ABC, abstractmethod
from enum import Enum


# 类型变量定义（必须在使用前定义）
T_co = TypeVar('T_co', covariant=True)
T_contra = TypeVar('T_contra', contravariant=True)


class DataDict(Dict[str, Any]):
    """数据字典类型别名"""
    pass


@runtime_checkable
class DataModelProtocol(Protocol):
    """
    数据模型协议
    所有传入表格管理器的数据模型必须实现此协议
    
    此协议确保：
    1. 类型安全的属性访问
    2. 可序列化到字典
    3. 支持唯一标识
    
    使用说明：
    - 使用@runtime_checkable装饰器使其可用于isinstance检查
    - 所有数据模型必须至少实现id属性和to_dict方法
    - get方法、__getitem__、__contains__提供默认实现
    """
    
    @property
    @abstractmethod
    def id(self) -> Optional[int]:
        """获取实体唯一标识ID"""
        ...
    
    @abstractmethod
    def to_dict(self) -> DataDict:
        """
        将模型转换为字典表示
        
        Returns:
            包含所有属性的字典
        """
        ...
    
    def get(self, key: str, default: Any = None) -> Any:
        """
        按键获取属性值（兼容字典访问方式）
        
        Args:
            key: 属性名
            default: 默认值
        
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
        
        Args:
            key: 属性名
        
        Returns:
            属性是否存在
        """
        return hasattr(self, key)


@runtime_checkable
class TableDataProvider(Protocol[T_co]):
    """
    表格数据提供者协议
    定义表格数据的访问接口，解耦UI与数据来源
    
    此协议允许：
    1. UI组件不直接依赖具体的Service实现
    2. 可以轻松替换数据源（如从数据库切换到API）
    3. 支持依赖注入和测试模拟
    """
    
    @abstractmethod
    def get_all(self) -> List[T_co]:
        """获取所有数据项"""
        ...
    
    @abstractmethod
    def search(self, keyword: str) -> List[T_co]:
        """
        按关键词搜索数据
        
        Args:
            keyword: 搜索关键词
        
        Returns:
            匹配的数据项列表
        """
        ...
    
    @abstractmethod
    def get_by_id(self, item_id: int) -> Optional[T_co]:
        """
        按ID获取数据项
        
        Args:
            item_id: 数据项ID
        
        Returns:
            数据项或None
        """
        ...


class TableActionType(Enum):
    """表格操作类型枚举"""
    ADD = "add"
    EDIT = "edit"
    DELETE = "delete"
    REFRESH = "refresh"
    SEARCH = "search"
    SELECT = "select"


@runtime_checkable
class TableActionListener(Protocol):
    """
    表格操作监听器协议
    定义表格操作的回调接口
    
    使用说明：
    - 实现此协议的类可以接收表格UI组件的所有操作事件
    - 所有方法都是可选的（使用try-except处理）
    """
    
    def on_add(self) -> None:
        """添加按钮点击回调"""
        ...
    
    def on_edit(self, selected_item: Optional[DataModelProtocol]) -> None:
        """
        编辑按钮点击回调
        
        Args:
            selected_item: 当前选中的数据项
        """
        ...
    
    def on_delete(self, selected_item: Optional[DataModelProtocol]) -> None:
        """
        删除按钮点击回调
        
        Args:
            selected_item: 当前选中的数据项
        """
        ...
    
    def on_refresh(self) -> None:
        """刷新按钮点击回调"""
        ...
    
    def on_search(self, keyword: str) -> None:
        """
        搜索文本变化回调
        
        Args:
            keyword: 搜索关键词
        """
        ...
    
    def on_select(self, selected_item: Optional[DataModelProtocol], row: int) -> None:
        """
        行选择变化回调
        
        Args:
            selected_item: 选中的数据项
            row: 选中的行索引
        """
        ...


class AbstractTableController(ABC, Generic[T_co]):
    """
    抽象表格控制器基类
    
    作为UI组件和业务逻辑之间的桥梁，实现：
    1. 事件转发：将UI事件转发给业务逻辑
    2. 数据管理：管理表格数据的生命周期
    3. 状态同步：同步UI和数据状态
    
    设计模式：MVC中的Controller角色
    """
    
    def __init__(self, data_provider: TableDataProvider[T_co]):
        """
        初始化控制器
        
        Args:
            data_provider: 数据提供者
        """
        self._data_provider: TableDataProvider[T_co] = data_provider
        self._listeners: List[TableActionListener] = []
        self._current_data: List[T_co] = []
    
    def add_listener(self, listener: TableActionListener) -> None:
        """
        添加操作监听器
        
        Args:
            listener: 监听器实例
        """
        self._listeners.append(listener)
    
    def remove_listener(self, listener: TableActionListener) -> None:
        """
        移除操作监听器
        
        Args:
            listener: 监听器实例
        """
        if listener in self._listeners:
            self._listeners.remove(listener)
    
    def notify_listeners(self, action: TableActionType, **kwargs) -> None:
        """
        通知所有监听器
        
        Args:
            action: 操作类型
            **kwargs: 额外参数
        """
        for listener in self._listeners:
            try:
                self._dispatch_action(listener, action, **kwargs)
            except AttributeError:
                # 监听器可能没有实现所有方法，忽略
                continue
    
    def _dispatch_action(self, listener: TableActionListener, action: TableActionType, **kwargs) -> None:
        """
        分发操作到对应的监听器方法
        
        Args:
            listener: 监听器实例
            action: 操作类型
            **kwargs: 额外参数
        """
        if action == TableActionType.ADD:
            listener.on_add()
        elif action == TableActionType.EDIT:
            listener.on_edit(kwargs.get('selected_item'))
        elif action == TableActionType.DELETE:
            listener.on_delete(kwargs.get('selected_item'))
        elif action == TableActionType.REFRESH:
            listener.on_refresh()
        elif action == TableActionType.SEARCH:
            listener.on_search(kwargs.get('keyword', ''))
        elif action == TableActionType.SELECT:
            listener.on_select(
                kwargs.get('selected_item'),
                kwargs.get('row', -1)
            )
    
    @property
    def data_provider(self) -> TableDataProvider[T_co]:
        """获取数据提供者"""
        return self._data_provider
    
    @property
    def current_data(self) -> List[T_co]:
        """获取当前数据列表"""
        return self._current_data
    
    def load_data(self) -> List[T_co]:
        """
        从数据提供者加载所有数据
        
        Returns:
            数据列表
        """
        self._current_data = self._data_provider.get_all()
        return self._current_data
    
    def search_data(self, keyword: str) -> List[T_co]:
        """
        搜索数据
        
        Args:
            keyword: 搜索关键词
        
        Returns:
            匹配的数据列表
        """
        if not keyword:
            return self.load_data()
        
        self._current_data = self._data_provider.search(keyword)
        return self._current_data
