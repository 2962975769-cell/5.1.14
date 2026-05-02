"""
通用表格管理基类
用于消除重复的表格加载和管理代码

重构说明：
1. 使用DataModelProtocol协议约束数据模型类型
2. 消除动态反射检查（hasattr），使用协议接口
3. 拆分SearchableTableWidget，剥离内部事件绑定逻辑
4. 提取UI参数为可配置属性，避免魔法数字硬编码
"""
from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional, TypeVar, Generic, Callable, Union
from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton,
    QTableWidget, QTableWidgetItem, QHeaderView, QLabel,
    QLineEdit, QAbstractItemView
)
from PyQt5.QtCore import Qt, pyqtSignal, QObject
from PyQt5.QtGui import QFont

# 导入协议定义
from core.protocols import (
    DataModelProtocol,
    TableDataProvider,
    TableActionListener,
    DataDict
)


# 类型变量定义
T = TypeVar('T', bound=DataModelProtocol)


# 默认UI配置常量
class DefaultUIConfig:
    """默认UI配置常量"""
    BUTTON_MIN_HEIGHT: int = 35
    SEARCH_BOX_WIDTH: int = 200
    LAYOUT_SPACING: int = 10
    LAYOUT_MARGINS: int = 0
    TABLE_ALT_ROW_COLORS: bool = True
    TABLE_EDIT_TRIGGERS: QAbstractItemView.EditTriggers = QTableWidget.NoEditTriggers
    TABLE_SELECTION_BEHAVIOR: QAbstractItemView.SelectionBehavior = QAbstractItemView.SelectRows


class TableColumnConfig:
    """
    表格列配置
    
    配置表格列的显示属性和数据绑定方式
    """
    
    def __init__(self, 
                 header: str, 
                 data_key: str = None,
                 width: int = None,
                 stretch: bool = True,
                 formatter: Callable[[Any], str] = None,
                 visible: bool = True,
                 sortable: bool = True,
                 alignment: Qt.Alignment = Qt.AlignLeft | Qt.AlignVCenter):
        """
        Args:
            header: 列标题
            data_key: 数据键名（用于从模型字典中获取值）
            width: 列宽度
            stretch: 是否自动拉伸
            formatter: 自定义格式化函数
            visible: 是否可见
            sortable: 是否可排序
            alignment: 单元格对齐方式
        """
        self.header = header
        self.data_key = data_key or header.lower()
        self.width = width
        self.stretch = stretch
        self.formatter = formatter
        self.visible = visible
        self.sortable = sortable
        self.alignment = alignment
    
    def format_value(self, value: Any) -> str:
        """
        格式化值为显示字符串
        
        Args:
            value: 原始值
        
        Returns:
            格式化后的字符串
        """
        if self.formatter:
            return self.formatter(value)
        
        if value is None:
            return ""
        
        return str(value)


class BaseTableManager(Generic[T], ABC):
    """
    通用表格管理器基类
    
    职责：
    - 管理表格数据的展示和更新
    - 处理表格的选择和导航
    - 不直接绑定UI事件，仅提供数据接口
    """
    
    def __init__(self, 
                 table_widget: QTableWidget,
                 columns: List[TableColumnConfig],
                 config: Optional[Dict[str, Any]] = None):
        """
        Args:
            table_widget: QTableWidget实例
            columns: 列配置列表
            config: 可选配置（覆盖默认UI配置）
        """
        self.table = table_widget
        self.columns = columns
        self._data: List[T] = []
        self._config = config or {}
        
        # 合并默认配置和用户配置
        self._selection_behavior = self._config.get(
            'selection_behavior',
            DefaultUIConfig.TABLE_SELECTION_BEHAVIOR
        )
        self._alt_row_colors = self._config.get(
            'alternating_row_colors',
            DefaultUIConfig.TABLE_ALT_ROW_COLORS
        )
        self._edit_triggers = self._config.get(
            'edit_triggers',
            DefaultUIConfig.TABLE_EDIT_TRIGGERS
        )
        
        self._init_table()
    
    def _init_table(self) -> None:
        """初始化表格UI"""
        # 过滤可见列
        visible_columns = [col for col in self.columns if col.visible]
        
        # 设置列数
        self.table.setColumnCount(len(visible_columns))
        
        # 设置表头
        headers = [col.header for col in visible_columns]
        self.table.setHorizontalHeaderLabels(headers)
        
        # 设置列宽和对齐
        for i, col in enumerate(visible_columns):
            if col.width:
                self.table.setColumnWidth(i, col.width)
            if col.stretch:
                self.table.horizontalHeader().setSectionResizeMode(i, QHeaderView.Stretch)
        
        # 设置表格行为
        self.table.setSelectionBehavior(self._selection_behavior)
        self.table.setAlternatingRowColors(self._alt_row_colors)
        self.table.setEditTriggers(self._edit_triggers)
    
    @abstractmethod
    def _get_value(self, item: T, column: TableColumnConfig, row: int) -> Any:
        """
        从数据项中获取指定列的值
        子类必须实现此方法
        
        Args:
            item: 数据项（符合DataModelProtocol协议）
            column: 列配置
            row: 行索引
        
        Returns:
            单元格的值
        """
        ...
    
    def set_data(self, data: List[T]) -> None:
        """
        设置表格数据
        
        Args:
            data: 数据项列表（每个项必须符合DataModelProtocol协议）
        """
        self._data = data
        self._refresh_table()
    
    def get_data(self) -> List[T]:
        """获取表格数据"""
        return self._data
    
    def get_selected_item(self) -> Optional[T]:
        """
        获取选中的数据项
        
        Returns:
            选中的数据项或None
        """
        current_row = self.table.currentRow()
        if 0 <= current_row < len(self._data):
            return self._data[current_row]
        return None
    
    def get_selected_row(self) -> int:
        """获取选中的行索引"""
        return self.table.currentRow()
    
    def get_data_at(self, row: int) -> Optional[T]:
        """
        获取指定行的数据项
        
        Args:
            row: 行索引
        
        Returns:
            数据项或None
        """
        if 0 <= row < len(self._data):
            return self._data[row]
        return None
    
    def _refresh_table(self) -> None:
        """刷新表格显示"""
        self.table.setRowCount(0)
        self.table.setRowCount(len(self._data))
        
        visible_columns = [col for col in self.columns if col.visible]
        
        for row, item in enumerate(self._data):
            for col_idx, column in enumerate(visible_columns):
                value = self._get_value(item, column, row)
                display_text = column.format_value(value)
                table_item = QTableWidgetItem(display_text)
                table_item.setTextAlignment(column.alignment)
                
                # 支持自定义数据（用于排序等）
                if isinstance(value, (int, float)):
                    table_item.setData(Qt.UserRole, value)
                
                self.table.setItem(row, col_idx, table_item)
    
    def clear(self) -> None:
        """清空表格"""
        self._data = []
        self.table.setRowCount(0)
    
    def select_row(self, row: int) -> None:
        """选中指定行"""
        if 0 <= row < self.table.rowCount():
            self.table.selectRow(row)
    
    def scroll_to_row(self, row: int) -> None:
        """滚动到指定行"""
        if 0 <= row < self.table.rowCount():
            self.table.scrollToItem(self.table.item(row, 0))
    
    def row_count(self) -> int:
        """获取表格行数"""
        return self.table.rowCount()
    
    def column_count(self) -> int:
        """获取表格列数"""
        return self.table.columnCount()


class ModelTableManager(BaseTableManager[T]):
    """
    基于数据模型的表格管理器（使用DataModelProtocol协议）
    
    职责：
    - 使用协议接口访问数据模型，消除动态反射检查
    - 提供类型安全的数据访问
    
    重要：传入的数据项必须符合DataModelProtocol协议
    """
    
    def _get_value(self, item: T, column: TableColumnConfig, row: int) -> Any:
        """
        从模型对象获取值
        
        重要：使用DataModelProtocol协议接口，不再使用hasattr动态检查
        
        Args:
            item: 数据项（必须符合DataModelProtocol协议）
            column: 列配置
            row: 行索引
        
        Returns:
            单元格的值
        """
        # 使用协议接口访问数据，优先使用to_dict方法
        data_dict = item.to_dict()
        value = data_dict.get(column.data_key)
        
        # 如果to_dict中没有，尝试使用get方法
        if value is None:
            value = item.get(column.data_key)
        
        return value


class TableActionPanelSignals(QObject):
    """
    表格操作面板信号类
    
    职责：
    - 定义所有可发射的信号
    - 将信号暴露给外部调用者，而非在组件内部直接执行回调
    
    这样设计的好处：
    1. 解耦UI组件和业务逻辑
    2. 支持多监听器模式
    3. 易于测试和维护
    """
    # 按钮点击信号
    add_clicked = pyqtSignal()
    edit_clicked = pyqtSignal()
    delete_clicked = pyqtSignal()
    refresh_clicked = pyqtSignal()
    
    # 搜索信号
    search_text_changed = pyqtSignal(str)
    search_return_pressed = pyqtSignal(str)
    
    # 表格操作信号
    row_selected = pyqtSignal(int)
    row_double_clicked = pyqtSignal(int)


class TableActionPanel(QWidget):
    """
    表格操作面板（纯UI容器组件）
    
    职责：
    - 仅作为UI容器，提供按钮和搜索框等UI元素
    - 不直接绑定业务逻辑回调
    - 通过信号将事件暴露给外部调用者
    
    设计原则：
    1. 单一职责：仅负责UI展示和信号发射
    2. 可配置：所有UI参数均可配置
    3. 不依赖业务逻辑：不直接调用业务代码
    """
    
    def __init__(self,
                 add_text: str = "添加",
                 edit_text: str = "编辑",
                 delete_text: str = "删除",
                 refresh_text: str = "🔄 刷新",
                 search_placeholder: str = "输入关键词搜索...",
                 search_label: str = "搜索:",
                 parent=None,
                 config: Optional[Dict[str, Any]] = None):
        """
        Args:
            add_text: 添加按钮文本
            edit_text: 编辑按钮文本
            delete_text: 删除按钮文本
            refresh_text: 刷新按钮文本
            search_placeholder: 搜索框占位符
            search_label: 搜索标签文本
            parent: 父组件
            config: UI配置（覆盖默认值）
        """
        super().__init__(parent)
        
        # 初始化信号对象
        self.signals = TableActionPanelSignals()
        
        # 合并配置
        self._config = config or {}
        
        # UI参数（可配置）
        self._button_min_height = self._config.get(
            'button_min_height',
            DefaultUIConfig.BUTTON_MIN_HEIGHT
        )
        self._search_box_width = self._config.get(
            'search_box_width',
            DefaultUIConfig.SEARCH_BOX_WIDTH
        )
        self._layout_spacing = self._config.get(
            'layout_spacing',
            DefaultUIConfig.LAYOUT_SPACING
        )
        self._layout_margins = self._config.get(
            'layout_margins',
            DefaultUIConfig.LAYOUT_MARGINS
        )
        
        # 显示控制
        self._show_add = self._config.get('show_add', True)
        self._show_edit = self._config.get('show_edit', True)
        self._show_delete = self._config.get('show_delete', True)
        self._show_search = self._config.get('show_search', True)
        self._show_refresh = self._config.get('show_refresh', True)
        
        # 初始化UI
        self._init_ui(add_text, edit_text, delete_text, 
                      refresh_text, search_placeholder, search_label)
        self._connect_signals()
    
    def _init_ui(self, add_text: str, edit_text: str, delete_text: str,
                 refresh_text: str, search_placeholder: str, search_label: str) -> None:
        """初始化UI组件"""
        layout = QHBoxLayout(self)
        layout.setContentsMargins(
            self._layout_margins,
            self._layout_margins,
            self._layout_margins,
            self._layout_margins
        )
        layout.setSpacing(self._layout_spacing)
        
        # 添加按钮
        if self._show_add:
            self.add_btn = QPushButton(add_text)
            self.add_btn.setMinimumHeight(self._button_min_height)
            layout.addWidget(self.add_btn)
        
        # 编辑按钮
        if self._show_edit:
            self.edit_btn = QPushButton(edit_text)
            self.edit_btn.setMinimumHeight(self._button_min_height)
            layout.addWidget(self.edit_btn)
        
        # 删除按钮
        if self._show_delete:
            self.delete_btn = QPushButton(delete_text)
            self.delete_btn.setMinimumHeight(self._button_min_height)
            layout.addWidget(self.delete_btn)
        
        # 弹性空间
        layout.addStretch()
        
        # 搜索框
        if self._show_search:
            if search_label:
                self.search_label = QLabel(search_label)
                layout.addWidget(self.search_label)
            
            self.search_edit = QLineEdit()
            self.search_edit.setPlaceholderText(search_placeholder)
            self.search_edit.setMaximumWidth(self._search_box_width)
            layout.addWidget(self.search_edit)
        
        # 刷新按钮
        if self._show_refresh:
            self.refresh_btn = QPushButton(refresh_text)
            self.refresh_btn.setMinimumHeight(self._button_min_height)
            layout.addWidget(self.refresh_btn)
    
    def _connect_signals(self) -> None:
        """连接UI信号到自定义信号"""
        # 按钮点击信号
        if self._show_add and hasattr(self, 'add_btn'):
            self.add_btn.clicked.connect(self.signals.add_clicked)
        
        if self._show_edit and hasattr(self, 'edit_btn'):
            self.edit_btn.clicked.connect(self.signals.edit_clicked)
        
        if self._show_delete and hasattr(self, 'delete_btn'):
            self.delete_btn.clicked.connect(self.signals.delete_clicked)
        
        if self._show_refresh and hasattr(self, 'refresh_btn'):
            self.refresh_btn.clicked.connect(self.signals.refresh_clicked)
        
        # 搜索信号
        if self._show_search and hasattr(self, 'search_edit'):
            self.search_edit.textChanged.connect(self._on_search_text_changed)
            self.search_edit.returnPressed.connect(self._on_search_return_pressed)
    
    def _on_search_text_changed(self, text: str) -> None:
        """搜索文本变化时触发"""
        self.signals.search_text_changed.emit(text.strip())
    
    def _on_search_return_pressed(self) -> None:
        """搜索框回车时触发"""
        if hasattr(self, 'search_edit'):
            self.signals.search_return_pressed.emit(self.search_edit.text().strip())
    
    # ========== 公开方法 ==========
    
    def get_search_text(self) -> str:
        """获取搜索框文本（已去空格）"""
        if self._show_search and hasattr(self, 'search_edit'):
            return self.search_edit.text().strip()
        return ""
    
    def set_search_text(self, text: str) -> None:
        """设置搜索框文本"""
        if self._show_search and hasattr(self, 'search_edit'):
            self.search_edit.setText(text)
    
    def clear_search(self) -> None:
        """清空搜索框"""
        if self._show_search and hasattr(self, 'search_edit'):
            self.search_edit.clear()
    
    def set_button_enabled(self, button_type: str, enabled: bool) -> None:
        """
        设置按钮启用状态
        
        Args:
            button_type: 按钮类型 ('add', 'edit', 'delete', 'refresh')
            enabled: 是否启用
        """
        button_map = {
            'add': getattr(self, 'add_btn', None),
            'edit': getattr(self, 'edit_btn', None),
            'delete': getattr(self, 'delete_btn', None),
            'refresh': getattr(self, 'refresh_btn', None),
        }
        
        btn = button_map.get(button_type)
        if btn is not None:
            btn.setEnabled(enabled)
    
    def get_ui_config(self) -> Dict[str, Any]:
        """获取当前UI配置"""
        return {
            'button_min_height': self._button_min_height,
            'search_box_width': self._search_box_width,
            'layout_spacing': self._layout_spacing,
            'layout_margins': self._layout_margins,
        }


class SearchableTableWidget(QWidget):
    """
    可搜索的表格组件（重构版）
    
    职责：
    - 整合表格和操作面板
    - 仅作为容器，不直接绑定业务逻辑
    - 通过信号暴露所有事件给外部调用者
    
    设计原则：
    1. 纯UI容器，不包含业务逻辑
    2. 所有事件通过信号暴露
    3. 可配置化设计
    """
    
    def __init__(self,
                 columns: List[TableColumnConfig],
                 parent=None,
                 table_config: Optional[Dict[str, Any]] = None,
                 panel_config: Optional[Dict[str, Any]] = None):
        """
        Args:
            columns: 列配置列表
            parent: 父组件
            table_config: 表格管理器配置
            panel_config: 操作面板配置
        """
        super().__init__(parent)
        
        # 初始化信号
        self.signals = TableActionPanelSignals()
        
        # 配置
        self._table_config = table_config or {}
        self._panel_config = panel_config or {}
        
        # 初始化UI
        self._init_ui(columns)
        self._connect_signals()
    
    def _init_ui(self, columns: List[TableColumnConfig]) -> None:
        """初始化UI组件"""
        layout = QVBoxLayout(self)
        layout.setSpacing(self._panel_config.get('layout_spacing', DefaultUIConfig.LAYOUT_SPACING))
        layout.setContentsMargins(0, 0, 0, 0)
        
        # 创建操作面板
        self.action_panel = TableActionPanel(parent=self, config=self._panel_config)
        layout.addWidget(self.action_panel)
        
        # 创建表格
        self.table = QTableWidget()
        layout.addWidget(self.table)
        
        # 创建表格管理器
        self.table_manager = ModelTableManager(
            self.table,
            columns,
            self._table_config
        )
    
    def _connect_signals(self) -> None:
        """连接操作面板信号到组件信号"""
        # 转发操作面板信号
        self.action_panel.signals.add_clicked.connect(self.signals.add_clicked)
        self.action_panel.signals.edit_clicked.connect(self.signals.edit_clicked)
        self.action_panel.signals.delete_clicked.connect(self.signals.delete_clicked)
        self.action_panel.signals.refresh_clicked.connect(self.signals.refresh_clicked)
        self.action_panel.signals.search_text_changed.connect(self.signals.search_text_changed)
        self.action_panel.signals.search_return_pressed.connect(self.signals.search_return_pressed)
        
        # 表格选择信号
        self.table.itemSelectionChanged.connect(self._on_selection_changed)
        self.table.cellDoubleClicked.connect(self.signals.row_double_clicked)
    
    def _on_selection_changed(self) -> None:
        """表格选择变化时触发"""
        selected_row = self.table_manager.get_selected_row()
        if selected_row >= 0:
            self.signals.row_selected.emit(selected_row)
    
    # ========== 数据操作方法 ==========
    
    def set_data(self, data: List[T]) -> None:
        """
        设置表格数据
        
        Args:
            data: 数据项列表（必须符合DataModelProtocol协议）
        """
        self.table_manager.set_data(data)
    
    def get_data(self) -> List[T]:
        """获取表格数据"""
        return self.table_manager.get_data()
    
    def get_selected_item(self) -> Optional[T]:
        """获取选中的数据项"""
        return self.table_manager.get_selected_item()
    
    def get_selected_row(self) -> int:
        """获取选中的行索引"""
        return self.table_manager.get_selected_row()
    
    def refresh(self, data: Optional[List[T]] = None) -> None:
        """
        刷新表格
        
        Args:
            data: 可选的新数据列表
        """
        if data is not None:
            self.set_data(data)
        else:
            # 重新设置现有数据以触发刷新
            current_data = self.table_manager.get_data()
            self.table_manager.set_data(current_data)
    
    def clear(self) -> None:
        """清空表格"""
        self.table_manager.clear()
    
    # ========== 搜索相关方法 ==========
    
    def get_search_text(self) -> str:
        """获取搜索框文本"""
        return self.action_panel.get_search_text()
    
    def set_search_text(self, text: str) -> None:
        """设置搜索框文本"""
        self.action_panel.set_search_text(text)
    
    def clear_search(self) -> None:
        """清空搜索框"""
        self.action_panel.clear_search()
    
    # ========== UI控制方法 ==========
    
    def set_button_enabled(self, button_type: str, enabled: bool) -> None:
        """
        设置按钮启用状态
        
        Args:
            button_type: 按钮类型 ('add', 'edit', 'delete', 'refresh')
            enabled: 是否启用
        """
        self.action_panel.set_button_enabled(button_type, enabled)
    
    def update_edit_delete_buttons(self) -> None:
        """根据选择状态更新编辑和删除按钮的启用状态"""
        has_selection = self.get_selected_item() is not None
        self.set_button_enabled('edit', has_selection)
        self.set_button_enabled('delete', has_selection)
