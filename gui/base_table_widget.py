"""
通用表格管理基类
用于消除重复的表格加载和管理代码
"""
from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional, TypeVar, Generic, Callable
from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton,
    QTableWidget, QTableWidgetItem, QHeaderView, QLabel,
    QLineEdit, QMessageBox, QAbstractItemView
)
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QFont

T = TypeVar('T')


class TableColumnConfig:
    """表格列配置"""
    
    def __init__(self, 
                 header: str, 
                 data_key: str = None,
                 width: int = None,
                 stretch: bool = True,
                 formatter: Callable[[Any], str] = None,
                 visible: bool = True):
        """
        Args:
            header: 列标题
            data_key: 数据键名（用于从模型字典中获取值）
            width: 列宽度
            stretch: 是否自动拉伸
            formatter: 自定义格式化函数
            visible: 是否可见
        """
        self.header = header
        self.data_key = data_key or header.lower()
        self.width = width
        self.stretch = stretch
        self.formatter = formatter
        self.visible = visible


class BaseTableManager(Generic[T], ABC):
    """通用表格管理器基类"""
    
    def __init__(self, 
                 table_widget: QTableWidget,
                 columns: List[TableColumnConfig],
                 selection_behavior: QAbstractItemView.SelectionBehavior = QAbstractItemView.SelectRows):
        """
        Args:
            table_widget: QTableWidget实例
            columns: 列配置列表
            selection_behavior: 选择行为
        """
        self.table = table_widget
        self.columns = columns
        self._data: List[T] = []
        self._init_table(selection_behavior)
    
    def _init_table(self, selection_behavior):
        """初始化表格"""
        # 过滤可见列
        visible_columns = [col for col in self.columns if col.visible]
        
        # 设置列数
        self.table.setColumnCount(len(visible_columns))
        
        # 设置表头
        headers = [col.header for col in visible_columns]
        self.table.setHorizontalHeaderLabels(headers)
        
        # 设置列宽
        for i, col in enumerate(visible_columns):
            if col.width:
                self.table.setColumnWidth(i, col.width)
            if col.stretch:
                self.table.horizontalHeader().setSectionResizeMode(i, QHeaderView.Stretch)
        
        # 设置选择行为
        self.table.setSelectionBehavior(selection_behavior)
        self.table.setAlternatingRowColors(True)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
    
    @abstractmethod
    def _get_value(self, item: T, column: TableColumnConfig, row: int) -> Any:
        """
        从数据项中获取指定列的值
        子类必须实现此方法
        
        Args:
            item: 数据项
            column: 列配置
            row: 行索引
        
        Returns:
            单元格的值
        """
        pass
    
    def _format_value(self, value: Any, column: TableColumnConfig) -> str:
        """格式化值为字符串"""
        if column.formatter:
            return column.formatter(value)
        
        if value is None:
            return ""
        
        return str(value)
    
    def set_data(self, data: List[T]):
        """设置表格数据"""
        self._data = data
        self._refresh_table()
    
    def get_data(self) -> List[T]:
        """获取表格数据"""
        return self._data
    
    def get_selected_item(self) -> Optional[T]:
        """获取选中的数据项"""
        current_row = self.table.currentRow()
        if 0 <= current_row < len(self._data):
            return self._data[current_row]
        return None
    
    def get_selected_row(self) -> int:
        """获取选中的行索引"""
        return self.table.currentRow()
    
    def _refresh_table(self):
        """刷新表格显示"""
        self.table.setRowCount(0)
        self.table.setRowCount(len(self._data))
        
        visible_columns = [col for col in self.columns if col.visible]
        
        for row, item in enumerate(self._data):
            for col_idx, column in enumerate(visible_columns):
                value = self._get_value(item, column, row)
                display_text = self._format_value(value, column)
                table_item = QTableWidgetItem(display_text)
                
                # 支持自定义数据（用于排序等）
                if isinstance(value, (int, float)):
                    table_item.setData(Qt.UserRole, value)
                
                self.table.setItem(row, col_idx, table_item)
    
    def clear(self):
        """清空表格"""
        self._data = []
        self.table.setRowCount(0)
    
    def select_row(self, row: int):
        """选中指定行"""
        if 0 <= row < self.table.rowCount():
            self.table.selectRow(row)
    
    def scroll_to_row(self, row: int):
        """滚动到指定行"""
        if 0 <= row < self.table.rowCount():
            self.table.scrollToItem(self.table.item(row, 0))


class ModelTableManager(BaseTableManager[T]):
    """基于数据模型的表格管理器（使用to_dict方法）"""
    
    def _get_value(self, item: T, column: TableColumnConfig, row: int) -> Any:
        """从模型对象获取值"""
        if hasattr(item, 'to_dict'):
            data_dict = item.to_dict()
            value = data_dict.get(column.data_key)
            if value is None:
                # 尝试直接访问属性
                if hasattr(item, column.data_key):
                    value = getattr(item, column.data_key)
            return value
        elif isinstance(item, dict):
            return item.get(column.data_key)
        return None


class TableActionPanel(QWidget):
    """表格操作面板（包含添加、编辑、删除按钮）"""
    
    def __init__(self, 
                 add_text: str = "添加",
                 edit_text: str = "编辑",
                 delete_text: str = "删除",
                 parent=None):
        super().__init__(parent)
        
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        
        # 添加按钮
        self.add_btn = QPushButton(add_text)
        self.add_btn.setMinimumHeight(35)
        layout.addWidget(self.add_btn)
        
        # 编辑按钮
        self.edit_btn = QPushButton(edit_text)
        self.edit_btn.setMinimumHeight(35)
        layout.addWidget(self.edit_btn)
        
        # 删除按钮
        self.delete_btn = QPushButton(delete_text)
        self.delete_btn.setMinimumHeight(35)
        layout.addWidget(self.delete_btn)
        
        layout.addStretch()
        
        # 搜索框
        search_label = QLabel("搜索:")
        layout.addWidget(search_label)
        
        self.search_edit = QLineEdit()
        self.search_edit.setPlaceholderText("输入关键词搜索...")
        self.search_edit.setMaximumWidth(200)
        layout.addWidget(self.search_edit)
        
        # 刷新按钮
        self.refresh_btn = QPushButton("🔄 刷新")
        self.refresh_btn.setMinimumHeight(35)
        layout.addWidget(self.refresh_btn)
    
    def connect_add(self, callback):
        """连接添加按钮事件"""
        self.add_btn.clicked.connect(callback)
    
    def connect_edit(self, callback):
        """连接编辑按钮事件"""
        self.edit_btn.clicked.connect(callback)
    
    def connect_delete(self, callback):
        """连接删除按钮事件"""
        self.delete_btn.clicked.connect(callback)
    
    def connect_search(self, callback):
        """连接搜索事件"""
        self.search_edit.textChanged.connect(callback)
    
    def connect_refresh(self, callback):
        """连接刷新事件"""
        self.refresh_btn.clicked.connect(callback)
    
    def get_search_text(self) -> str:
        """获取搜索文本"""
        return self.search_edit.text().strip()
    
    def clear_search(self):
        """清空搜索框"""
        self.search_edit.clear()


class SearchableTableWidget(QWidget):
    """可搜索的表格组件（整合表格和操作面板）"""
    
    def __init__(self,
                 columns: List[TableColumnConfig],
                 add_callback=None,
                 edit_callback=None,
                 delete_callback=None,
                 search_callback=None,
                 parent=None):
        super().__init__(parent)
        
        layout = QVBoxLayout(self)
        layout.setSpacing(10)
        
        # 创建操作面板
        self.action_panel = TableActionPanel()
        layout.addWidget(self.action_panel)
        
        # 创建表格
        self.table = QTableWidget()
        layout.addWidget(self.table)
        
        # 创建表格管理器
        self.table_manager = ModelTableManager(self.table, columns)
        
        # 连接事件
        if add_callback:
            self.action_panel.connect_add(add_callback)
        if edit_callback:
            self.action_panel.connect_edit(edit_callback)
            # 双击编辑
            self.table.doubleClicked.connect(edit_callback)
        if delete_callback:
            self.action_panel.connect_delete(delete_callback)
        if search_callback:
            self.action_panel.connect_search(search_callback)
    
    def set_data(self, data: List[Any]):
        """设置表格数据"""
        self.table_manager.set_data(data)
    
    def get_selected_item(self) -> Optional[Any]:
        """获取选中的数据项"""
        return self.table_manager.get_selected_item()
    
    def get_selected_row(self) -> int:
        """获取选中的行索引"""
        return self.table_manager.get_selected_row()
    
    def refresh(self, data: List[Any] = None):
        """刷新表格"""
        if data is not None:
            self.set_data(data)
        else:
            self.table_manager._refresh_table()
    
    def clear(self):
        """清空表格"""
        self.table_manager.clear()
