"""
核心模块包

包含：
- protocols.py: 核心协议定义
- 后续可扩展：错误处理、配置管理等
"""

from core.protocols import (
    DataModelProtocol,
    TableDataProvider,
    TableActionListener,
    TableActionType,
    AbstractTableController,
    DataDict
)

__all__ = [
    'DataModelProtocol',
    'TableDataProvider',
    'TableActionListener',
    'TableActionType',
    'AbstractTableController',
    'DataDict'
]
