import sys
import os
from datetime import datetime
from PyQt5.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QTabWidget, QStatusBar,
    QMessageBox, QDialog, QFormLayout, QLineEdit,
    QSpinBox, QComboBox, QDateEdit, QTextEdit,
    QTableWidget, QTableWidgetItem, QHeaderView,
    QSplitter, QFrame, QGroupBox, QCheckBox,
    QTimeEdit, QFileDialog, QScrollArea
)
from PyQt5.QtCore import Qt, QTimer, QDate, QTime
from PyQt5.QtGui import QFont, QPixmap, QIcon

from database.db_manager import DatabaseManager
from utils.config import Config
from utils.utils import get_days_until_expiry

class MainWindow(QMainWindow):
    """主窗口类"""
    
    def __init__(self, db_manager: DatabaseManager, config: Config):
        super().__init__()
        self.db_manager = db_manager
        self.config = config
        
        # 提醒定时器
        self.reminder_timer = QTimer()
        self.reminder_timer.timeout.connect(self.check_reminders)
        self.reminder_timer.start(60000)  # 每分钟检查一次
        
        # 初始化UI
        self.init_ui()
        
        # 加载初始数据
        self.load_dashboard_data()
    
    def init_ui(self):
        """初始化用户界面"""
        # 设置窗口属性
        self.setWindowTitle("智能药箱管家")
        self.setMinimumSize(1200, 800)
        self.resize(1200, 800)
        
        # 创建中心部件
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        # 创建主布局
        main_layout = QVBoxLayout(central_widget)
        main_layout.setContentsMargins(10, 10, 10, 10)
        main_layout.setSpacing(10)
        
        # 创建顶部标题栏
        header_layout = QHBoxLayout()
        
        # 应用标题
        title_label = QLabel("智能药箱管家")
        title_font = QFont()
        title_font.setPointSize(20)
        title_font.setBold(True)
        title_label.setFont(title_font)
        header_layout.addWidget(title_label)
        
        header_layout.addStretch()
        
        # 当前时间显示
        self.time_label = QLabel()
        time_font = QFont()
        time_font.setPointSize(12)
        self.time_label.setFont(time_font)
        self.update_time()
        header_layout.addWidget(self.time_label)
        
        # 时间更新定时器
        time_timer = QTimer(self)
        time_timer.timeout.connect(self.update_time)
        time_timer.start(1000)
        
        main_layout.addLayout(header_layout)
        
        # 创建标签页控件
        self.tab_widget = QTabWidget()
        self.tab_widget.setFont(QFont("Microsoft YaHei", 10))
        
        # 创建各个标签页
        self.create_dashboard_tab()
        self.create_medicines_tab()
        self.create_family_tab()
        self.create_medication_plans_tab()
        self.create_history_tab()
        self.create_ocr_tab()
        self.create_cv_tab()
        self.create_settings_tab()
        
        main_layout.addWidget(self.tab_widget)
        
        # 创建状态栏
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.status_bar.showMessage("就绪")
    
    def update_time(self):
        """更新时间显示"""
        current_time = datetime.now().strftime("%Y年%m月%d日 %H:%M:%S")
        self.time_label.setText(current_time)
    
    # ==================== 仪表盘标签页 ====================
    
    def create_dashboard_tab(self):
        """创建仪表盘标签页"""
        dashboard_widget = QWidget()
        layout = QVBoxLayout(dashboard_widget)
        layout.setSpacing(20)
        
        # 统计信息区域
        stats_group = QGroupBox("今日概览")
        stats_layout = QHBoxLayout(stats_group)
        stats_layout.setSpacing(30)
        
        # 待提醒药品数量
        self.reminder_count_label = self.create_stat_card(
            "今日待提醒", "0", "#FF6B6B"
        )
        stats_layout.addWidget(self.reminder_count_label)
        
        # 即将过期药品数量
        self.expiring_count_label = self.create_stat_card(
            "即将过期", "0", "#FFA94D"
        )
        stats_layout.addWidget(self.expiring_count_label)
        
        # 家庭成员数量
        self.member_count_label = self.create_stat_card(
            "家庭成员", "0", "#4DABF7"
        )
        stats_layout.addWidget(self.member_count_label)
        
        # 当前用药计划数量
        self.plan_count_label = self.create_stat_card(
            "用药计划", "0", "#69DB7C"
        )
        stats_layout.addWidget(self.plan_count_label)
        
        stats_layout.addStretch()
        layout.addWidget(stats_group)
        
        # 即将过期药品列表
        expiring_group = QGroupBox("即将过期药品提醒")
        expiring_layout = QVBoxLayout(expiring_group)
        
        self.expiring_table = QTableWidget()
        self.expiring_table.setColumnCount(4)
        self.expiring_table.setHorizontalHeaderLabels(["药品名称", "过期日期", "剩余天数", "状态"])
        self.expiring_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.expiring_table.setAlternatingRowColors(True)
        expiring_layout.addWidget(self.expiring_table)
        
        layout.addWidget(expiring_group)
        
        # 今日用药计划
        plans_group = QGroupBox("今日用药计划")
        plans_layout = QVBoxLayout(plans_group)
        
        self.today_plans_table = QTableWidget()
        self.today_plans_table.setColumnCount(5)
        self.today_plans_table.setHorizontalHeaderLabels(["成员", "药品", "剂量", "时间建议", "状态"])
        self.today_plans_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.today_plans_table.setAlternatingRowColors(True)
        plans_layout.addWidget(self.today_plans_table)
        
        layout.addWidget(plans_group)
        
        self.tab_widget.addTab(dashboard_widget, "仪表盘")
    
    def create_stat_card(self, title: str, value: str, color: str) -> QFrame:
        """创建统计卡片"""
        card = QFrame()
        card.setFrameStyle(QFrame.StyledPanel | QFrame.Raised)
        card.setStyleSheet(f"""
            QFrame {{
                background-color: {color};
                border-radius: 10px;
                padding: 15px;
            }}
        """)
        
        layout = QVBoxLayout(card)
        layout.setSpacing(5)
        
        value_label = QLabel(value)
        value_font = QFont()
        value_font.setPointSize(24)
        value_font.setBold(True)
        value_label.setFont(value_font)
        value_label.setStyleSheet("color: white;")
        value_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(value_label)
        
        title_label = QLabel(title)
        title_font = QFont()
        title_font.setPointSize(12)
        title_label.setFont(title_font)
        title_label.setStyleSheet("color: white;")
        title_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(title_label)
        
        return card
    
    def load_dashboard_data(self):
        """加载仪表盘数据"""
        # 更新统计数据
        members = self.db_manager.get_all_members()
        plans = self.db_manager.get_active_plans()
        expiring = self.db_manager.get_expiring_medicines(30)
        
        # 更新统计卡片
        self.member_count_label.findChild(QLabel, None).setText(str(len(members)))
        # 重新设置卡片值
        for i in reversed(range(self.member_count_label.layout().count())):
            widget = self.member_count_label.layout().itemAt(i).widget()
            if widget and isinstance(widget, QLabel):
                if i == 0:  # 第一个是数值
                    widget.setText(str(len(members)))
                break
        
        # 重新创建统计卡片来正确显示
        # 这里简化处理，实际应该更新现有标签
        
        # 填充即将过期药品表格
        self.expiring_table.setRowCount(len(expiring))
        for row, med in enumerate(expiring):
            self.expiring_table.setItem(row, 0, QTableWidgetItem(med['name']))
            self.expiring_table.setItem(row, 1, QTableWidgetItem(str(med['expiry_date'])))
            
            days = get_days_until_expiry(med['expiry_date'])
            if days is not None:
                days_item = QTableWidgetItem(str(days))
                if days <= 7:
                    days_item.setForeground(Qt.red)
                elif days <= 30:
                    days_item.setForeground(Qt.darkYellow)
                self.expiring_table.setItem(row, 2, days_item)
                
                status = "即将过期" if days <= 7 else "注意"
                self.expiring_table.setItem(row, 3, QTableWidgetItem(status))
            else:
                self.expiring_table.setItem(row, 2, QTableWidgetItem("未知"))
                self.expiring_table.setItem(row, 3, QTableWidgetItem("未知"))
        
        # 填充今日用药计划
        self.today_plans_table.setRowCount(len(plans))
        for row, plan in enumerate(plans):
            self.today_plans_table.setItem(row, 0, QTableWidgetItem(plan['member_name']))
            self.today_plans_table.setItem(row, 1, QTableWidgetItem(plan['medicine_name']))
            
            dosage = f"{plan['dosage_per_time'] or '-'} {plan['dosage_unit'] or ''}"
            self.today_plans_table.setItem(row, 2, QTableWidgetItem(dosage))
            
            time_advice = plan['time_advice'] or "无"
            self.today_plans_table.setItem(row, 3, QTableWidgetItem(time_advice))
            
            status = "进行中" if plan['is_active'] else "已停用"
            self.today_plans_table.setItem(row, 4, QTableWidgetItem(status))
    
    # ==================== 药品管理标签页 ====================
    
    def create_medicines_tab(self):
        """创建药品管理标签页"""
        medicines_widget = QWidget()
        layout = QVBoxLayout(medicines_widget)
        
        # 工具栏
        toolbar_layout = QHBoxLayout()
        
        add_btn = QPushButton("添加药品")
        add_btn.clicked.connect(self.show_add_medicine_dialog)
        toolbar_layout.addWidget(add_btn)
        
        edit_btn = QPushButton("编辑药品")
        edit_btn.clicked.connect(self.edit_selected_medicine)
        toolbar_layout.addWidget(edit_btn)
        
        delete_btn = QPushButton("删除药品")
        delete_btn.clicked.connect(self.delete_selected_medicine)
        toolbar_layout.addWidget(delete_btn)
        
        toolbar_layout.addStretch()
        
        # 搜索框
        search_label = QLabel("搜索:")
        toolbar_layout.addWidget(search_label)
        
        self.medicine_search = QLineEdit()
        self.medicine_search.setPlaceholderText("输入药品名称搜索...")
        self.medicine_search.setMaximumWidth(200)
        self.medicine_search.textChanged.connect(self.search_medicines)
        toolbar_layout.addWidget(self.medicine_search)
        
        layout.addLayout(toolbar_layout)
        
        # 药品列表表格
        self.medicines_table = QTableWidget()
        self.medicines_table.setColumnCount(8)
        self.medicines_table.setHorizontalHeaderLabels([
            "ID", "药品名称", "通用名", "生产厂家", "有效期", "当前数量", "规格", "剂型"
        ])
        self.medicines_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.medicines_table.setSelectionBehavior(QTableWidget.SelectRows)
        self.medicines_table.setAlternatingRowColors(True)
        self.medicines_table.doubleClicked.connect(self.edit_selected_medicine)
        
        layout.addWidget(self.medicines_table)
        
        self.tab_widget.addTab(medicines_widget, "药品管理")
        self.load_medicines_table()
    
    def load_medicines_table(self, medicines=None):
        """加载药品列表"""
        if medicines is None:
            medicines = self.db_manager.get_all_medicines()
        
        self.medicines_table.setRowCount(len(medicines))
        for row, med in enumerate(medicines):
            self.medicines_table.setItem(row, 0, QTableWidgetItem(str(med['id'])))
            self.medicines_table.setItem(row, 1, QTableWidgetItem(med['name'] or ''))
            self.medicines_table.setItem(row, 2, QTableWidgetItem(med['generic_name'] or ''))
            self.medicines_table.setItem(row, 3, QTableWidgetItem(med['manufacturer'] or ''))
            self.medicines_table.setItem(row, 4, QTableWidgetItem(str(med['expiry_date'] or '')))
            self.medicines_table.setItem(row, 5, QTableWidgetItem(str(med['current_quantity'] or 0)))
            self.medicines_table.setItem(row, 6, QTableWidgetItem(med['specification'] or ''))
            self.medicines_table.setItem(row, 7, QTableWidgetItem(med['dosage_form'] or ''))
    
    def search_medicines(self, keyword):
        """搜索药品"""
        if keyword.strip():
            medicines = self.db_manager.search_medicines(keyword)
            self.load_medicines_table(medicines)
        else:
            self.load_medicines_table()
    
    def show_add_medicine_dialog(self):
        """显示添加药品对话框"""
        dialog = MedicineDialog(self.db_manager, self)
        if dialog.exec_() == QDialog.Accepted:
            self.load_medicines_table()
            self.load_dashboard_data()
            self.status_bar.showMessage("药品添加成功")
    
    def edit_selected_medicine(self):
        """编辑选中的药品"""
        current_row = self.medicines_table.currentRow()
        if current_row < 0:
            QMessageBox.warning(self, "提示", "请先选择要编辑的药品")
            return
        
        medicine_id = int(self.medicines_table.item(current_row, 0).text())
        dialog = MedicineDialog(self.db_manager, self, medicine_id)
        if dialog.exec_() == QDialog.Accepted:
            self.load_medicines_table()
            self.load_dashboard_data()
            self.status_bar.showMessage("药品信息更新成功")
    
    def delete_selected_medicine(self):
        """删除选中的药品"""
        current_row = self.medicines_table.currentRow()
        if current_row < 0:
            QMessageBox.warning(self, "提示", "请先选择要删除的药品")
            return
        
        medicine_id = int(self.medicines_table.item(current_row, 0).text())
        medicine_name = self.medicines_table.item(current_row, 1).text()
        
        reply = QMessageBox.question(
            self, "确认删除",
            f"确定要删除药品 \"{medicine_name}\" 吗？\n此操作不可恢复。",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            if self.db_manager.delete_medicine(medicine_id):
                self.load_medicines_table()
                self.load_dashboard_data()
                self.status_bar.showMessage("药品删除成功")
            else:
                QMessageBox.warning(self, "删除失败", "无法删除该药品，可能存在关联的用药计划")
    
    # ==================== 家庭成员标签页 ====================
    
    def create_family_tab(self):
        """创建家庭成员标签页"""
        family_widget = QWidget()
        layout = QVBoxLayout(family_widget)
        
        # 工具栏
        toolbar_layout = QHBoxLayout()
        
        add_btn = QPushButton("添加成员")
        add_btn.clicked.connect(self.show_add_member_dialog)
        toolbar_layout.addWidget(add_btn)
        
        edit_btn = QPushButton("编辑成员")
        edit_btn.clicked.connect(self.edit_selected_member)
        toolbar_layout.addWidget(edit_btn)
        
        delete_btn = QPushButton("删除成员")
        delete_btn.clicked.connect(self.delete_selected_member)
        toolbar_layout.addWidget(delete_btn)
        
        toolbar_layout.addStretch()
        layout.addLayout(toolbar_layout)
        
        # 成员列表表格
        self.members_table = QTableWidget()
        self.members_table.setColumnCount(6)
        self.members_table.setHorizontalHeaderLabels([
            "ID", "姓名", "年龄", "性别", "电话", "邮箱"
        ])
        self.members_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.members_table.setSelectionBehavior(QTableWidget.SelectRows)
        self.members_table.setAlternatingRowColors(True)
        self.members_table.doubleClicked.connect(self.edit_selected_member)
        
        layout.addWidget(self.members_table)
        
        self.tab_widget.addTab(family_widget, "家庭成员")
        self.load_members_table()
    
    def load_members_table(self):
        """加载成员列表"""
        members = self.db_manager.get_all_members()
        self.members_table.setRowCount(len(members))
        for row, member in enumerate(members):
            self.members_table.setItem(row, 0, QTableWidgetItem(str(member['id'])))
            self.members_table.setItem(row, 1, QTableWidgetItem(member['name'] or ''))
            self.members_table.setItem(row, 2, QTableWidgetItem(str(member['age'] or '')))
            self.members_table.setItem(row, 3, QTableWidgetItem(member['gender'] or ''))
            self.members_table.setItem(row, 4, QTableWidgetItem(member['phone'] or ''))
            self.members_table.setItem(row, 5, QTableWidgetItem(member['email'] or ''))
    
    def show_add_member_dialog(self):
        """显示添加成员对话框"""
        dialog = MemberDialog(self.db_manager, self)
        if dialog.exec_() == QDialog.Accepted:
            self.load_members_table()
            self.load_dashboard_data()
            self.status_bar.showMessage("成员添加成功")
    
    def edit_selected_member(self):
        """编辑选中的成员"""
        current_row = self.members_table.currentRow()
        if current_row < 0:
            QMessageBox.warning(self, "提示", "请先选择要编辑的成员")
            return
        
        member_id = int(self.members_table.item(current_row, 0).text())
        dialog = MemberDialog(self.db_manager, self, member_id)
        if dialog.exec_() == QDialog.Accepted:
            self.load_members_table()
            self.load_dashboard_data()
            self.status_bar.showMessage("成员信息更新成功")
    
    def delete_selected_member(self):
        """删除选中的成员"""
        current_row = self.members_table.currentRow()
        if current_row < 0:
            QMessageBox.warning(self, "提示", "请先选择要删除的成员")
            return
        
        member_id = int(self.members_table.item(current_row, 0).text())
        member_name = self.members_table.item(current_row, 1).text()
        
        reply = QMessageBox.question(
            self, "确认删除",
            f"确定要删除成员 \"{member_name}\" 吗？\n此操作不可恢复。",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            if self.db_manager.delete_member(member_id):
                self.load_members_table()
                self.load_dashboard_data()
                self.status_bar.showMessage("成员删除成功")
            else:
                QMessageBox.warning(self, "删除失败", "无法删除该成员，可能存在关联的用药计划")
    
    # ==================== 用药计划标签页 ====================
    
    def create_medication_plans_tab(self):
        """创建用药计划标签页"""
        plans_widget = QWidget()
        layout = QVBoxLayout(plans_widget)
        
        # 工具栏
        toolbar_layout = QHBoxLayout()
        
        add_btn = QPushButton("添加计划")
        add_btn.clicked.connect(self.show_add_plan_dialog)
        toolbar_layout.addWidget(add_btn)
        
        edit_btn = QPushButton("编辑计划")
        edit_btn.clicked.connect(self.edit_selected_plan)
        toolbar_layout.addWidget(edit_btn)
        
        toolbar_layout.addStretch()
        layout.addLayout(toolbar_layout)
        
        # 计划列表表格
        self.plans_table = QTableWidget()
        self.plans_table.setColumnCount(8)
        self.plans_table.setHorizontalHeaderLabels([
            "ID", "成员", "药品", "剂量/次", "次数/天", "时间建议", "开始日期", "状态"
        ])
        self.plans_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.plans_table.setSelectionBehavior(QTableWidget.SelectRows)
        self.plans_table.setAlternatingRowColors(True)
        self.plans_table.doubleClicked.connect(self.edit_selected_plan)
        
        layout.addWidget(self.plans_table)
        
        self.tab_widget.addTab(plans_widget, "用药计划")
        self.load_plans_table()
    
    def load_plans_table(self):
        """加载用药计划列表"""
        plans = self.db_manager.get_active_plans()
        self.plans_table.setRowCount(len(plans))
        for row, plan in enumerate(plans):
            self.plans_table.setItem(row, 0, QTableWidgetItem(str(plan['id'])))
            self.plans_table.setItem(row, 1, QTableWidgetItem(plan['member_name'] or ''))
            self.plans_table.setItem(row, 2, QTableWidgetItem(plan['medicine_name'] or ''))
            
            dosage = f"{plan['dosage_per_time'] or '-'} {plan['dosage_unit'] or ''}"
            self.plans_table.setItem(row, 3, QTableWidgetItem(dosage))
            
            self.plans_table.setItem(row, 4, QTableWidgetItem(str(plan['times_per_day'] or '-')))
            self.plans_table.setItem(row, 5, QTableWidgetItem(plan['time_advice'] or ''))
            self.plans_table.setItem(row, 6, QTableWidgetItem(str(plan['start_date'] or '')))
            
            status = "进行中" if plan['is_active'] else "已停用"
            status_item = QTableWidgetItem(status)
            if plan['is_active']:
                status_item.setForeground(Qt.darkGreen)
            else:
                status_item.setForeground(Qt.gray)
            self.plans_table.setItem(row, 7, status_item)
    
    def show_add_plan_dialog(self):
        """显示添加计划对话框"""
        dialog = MedicationPlanDialog(self.db_manager, self)
        if dialog.exec_() == QDialog.Accepted:
            self.load_plans_table()
            self.load_dashboard_data()
            self.status_bar.showMessage("用药计划添加成功")
    
    def edit_selected_plan(self):
        """编辑选中的计划"""
        current_row = self.plans_table.currentRow()
        if current_row < 0:
            QMessageBox.warning(self, "提示", "请先选择要编辑的计划")
            return
        
        plan_id = int(self.plans_table.item(current_row, 0).text())
        dialog = MedicationPlanDialog(self.db_manager, self, plan_id)
        if dialog.exec_() == QDialog.Accepted:
            self.load_plans_table()
            self.load_dashboard_data()
            self.status_bar.showMessage("用药计划更新成功")
    
    # ==================== 用药历史标签页 ====================
    
    def create_history_tab(self):
        """创建用药历史标签页"""
        history_widget = QWidget()
        layout = QVBoxLayout(history_widget)
        
        # 工具栏
        toolbar_layout = QHBoxLayout()
        
        refresh_btn = QPushButton("刷新")
        refresh_btn.clicked.connect(self.load_history_table)
        toolbar_layout.addWidget(refresh_btn)
        
        toolbar_layout.addStretch()
        layout.addLayout(toolbar_layout)
        
        # 历史记录表格
        self.history_table = QTableWidget()
        self.history_table.setColumnCount(7)
        self.history_table.setHorizontalHeaderLabels([
            "成员", "药品", "服用剂量", "服用时间", "是否漏服", "是否晚服", "备注"
        ])
        self.history_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.history_table.setAlternatingRowColors(True)
        
        layout.addWidget(self.history_table)
        
        self.tab_widget.addTab(history_widget, "用药历史")
        self.load_history_table()
    
    def load_history_table(self):
        """加载用药历史记录"""
        records = self.db_manager.get_medication_history(limit=100)
        self.history_table.setRowCount(len(records))
        for row, record in enumerate(records):
            self.history_table.setItem(row, 0, QTableWidgetItem(record['member_name'] or ''))
            self.history_table.setItem(row, 1, QTableWidgetItem(record['medicine_name'] or ''))
            
            dosage = f"{record['dosage_taken'] or '-'} {record['dosage_unit'] or ''}"
            self.history_table.setItem(row, 2, QTableWidgetItem(dosage))
            
            self.history_table.setItem(row, 3, QTableWidgetItem(str(record['taken_at'] or '')))
            
            skipped = "是" if record['is_skipped'] else "否"
            self.history_table.setItem(row, 4, QTableWidgetItem(skipped))
            
            late = "是" if record['is_late'] else "否"
            self.history_table.setItem(row, 5, QTableWidgetItem(late))
            
            self.history_table.setItem(row, 6, QTableWidgetItem(record['notes'] or ''))
    
    # ==================== OCR标签页 ====================
    
    def create_ocr_tab(self):
        """创建OCR标签页"""
        from gui.ocr_dialog import OCRWidget
        self.ocr_widget = OCRWidget(self.db_manager, self)
        self.tab_widget.addTab(self.ocr_widget, "OCR识别")
    
    # ==================== CV识别标签页 ====================
    
    def create_cv_tab(self):
        """创建CV识别标签页"""
        from gui.cv_dialog import CVWidget
        self.cv_widget = CVWidget(self.db_manager, self)
        self.tab_widget.addTab(self.cv_widget, "药品识别")
    
    # ==================== 设置标签页 ====================
    
    def create_settings_tab(self):
        """创建设置标签页"""
        settings_widget = QWidget()
        layout = QVBoxLayout(settings_widget)
        
        # OCR设置
        ocr_group = QGroupBox("OCR设置")
        ocr_layout = QFormLayout(ocr_group)
        
        self.tesseract_path_edit = QLineEdit()
        self.tesseract_path_edit.setPlaceholderText("Tesseract可执行文件路径（可选）")
        ocr_layout.addRow("Tesseract路径:", self.tesseract_path_edit)
        
        layout.addWidget(ocr_group)
        
        # 提醒设置
        reminder_group = QGroupBox("提醒设置")
        reminder_layout = QFormLayout(reminder_group)
        
        self.sound_check = QCheckBox("启用声音提醒")
        self.sound_check.setChecked(self.config.get('reminder_sound', True))
        reminder_layout.addRow(self.sound_check)
        
        self.popup_check = QCheckBox("启用弹窗提醒")
        self.popup_check.setChecked(self.config.get('reminder_popup', True))
        reminder_layout.addRow(self.popup_check)
        
        layout.addWidget(reminder_group)
        
        # 保存按钮
        save_layout = QHBoxLayout()
        save_layout.addStretch()
        
        save_btn = QPushButton("保存设置")
        save_btn.clicked.connect(self.save_settings)
        save_layout.addWidget(save_btn)
        
        layout.addLayout(save_layout)
        layout.addStretch()
        
        self.tab_widget.addTab(settings_widget, "系统设置")
    
    def save_settings(self):
        """保存设置"""
        self.config.set('reminder_sound', self.sound_check.isChecked())
        self.config.set('reminder_popup', self.popup_check.isChecked())
        
        tesseract_path = self.tesseract_path_edit.text().strip()
        if tesseract_path:
            self.config.set('tesseract_path', tesseract_path)
        
        QMessageBox.information(self, "成功", "设置已保存")
        self.status_bar.showMessage("设置已保存")
    
    # ==================== 提醒功能 ====================
    
    def check_reminders(self):
        """检查提醒"""
        reminders = self.db_manager.get_enabled_reminders()
        current_time = QTime.currentTime()
        current_time_str = current_time.toString("HH:mm")
        
        for reminder in reminders:
            remind_time = reminder['remind_time']
            if remind_time and current_time_str.startswith(remind_time[:5]):
                # 检查是否已经提醒过
                last_reminded = reminder.get('last_reminded_at')
                if last_reminded:
                    # 简单检查是否是今天
                    today_str = datetime.now().strftime("%Y-%m-%d")
                    if today_str in str(last_reminded):
                        continue
                
                # 显示提醒
                self.show_reminder_popup(reminder)
                
                # 更新提醒时间
                self.db_manager.update_reminder_time(reminder['id'])
    
    def show_reminder_popup(self, reminder):
        """显示提醒弹窗"""
        msg = QMessageBox(self)
        msg.setIcon(QMessageBox.Information)
        msg.setWindowTitle("用药提醒")
        
        member_name = reminder.get('member_name', '用户')
        medicine_name = reminder.get('medicine_name', '药品')
        dosage = reminder.get('dosage_per_time', 1)
        unit = reminder.get('dosage_unit', '片')
        
        msg.setText(f"【{member_name}】请服用【{medicine_name}】\n\n"
                   f"剂量: {dosage} {unit}\n"
                   f"时间: {datetime.now().strftime('%H:%M')}")
        
        msg.setStandardButtons(QMessageBox.Ok)
        
        # 播放声音
        if self.config.get('reminder_sound', True):
            try:
                import winsound
                winsound.MessageBeep()
            except:
                pass
        
        msg.exec_()

# ==================== 对话框类 ====================

class MedicineDialog(QDialog):
    """药品信息对话框"""
    
    def __init__(self, db_manager: DatabaseManager, parent=None, medicine_id=None):
        super().__init__(parent)
        self.db_manager = db_manager
        self.medicine_id = medicine_id
        self.setWindowTitle("添加药品" if medicine_id is None else "编辑药品")
        self.setMinimumSize(500, 600)
        self.init_ui()
        
        if medicine_id:
            self.load_medicine_data()
    
    def init_ui(self):
        """初始化UI"""
        layout = QVBoxLayout(self)
        
        # 创建滚动区域
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll_widget = QWidget()
        scroll_layout = QFormLayout(scroll_widget)
        
        # 基本信息
        scroll_layout.addRow(QLabel("基本信息"))
        
        self.name_edit = QLineEdit()
        self.name_edit.setPlaceholderText("药品名称")
        scroll_layout.addRow("药品名称*:", self.name_edit)
        
        self.generic_name_edit = QLineEdit()
        scroll_layout.addRow("通用名:", self.generic_name_edit)
        
        self.manufacturer_edit = QLineEdit()
        scroll_layout.addRow("生产厂家:", self.manufacturer_edit)
        
        self.batch_number_edit = QLineEdit()
        scroll_layout.addRow("批号:", self.batch_number_edit)
        
        # 有效期
        self.expiry_date_edit = QDateEdit()
        self.expiry_date_edit.setCalendarPopup(True)
        self.expiry_date_edit.setDate(QDate.currentDate().addYears(1))
        scroll_layout.addRow("有效期*:", self.expiry_date_edit)
        
        # 剂型和规格
        self.dosage_form_combo = QComboBox()
        self.dosage_form_combo.addItems(["", "片剂", "胶囊", "颗粒", "口服液", "注射剂", "外用", "其他"])
        scroll_layout.addRow("剂型:", self.dosage_form_combo)
        
        self.specification_edit = QLineEdit()
        scroll_layout.addRow("规格:", self.specification_edit)
        
        # 用量
        scroll_layout.addRow(QLabel("用法用量"))
        
        self.usage_edit = QLineEdit()
        scroll_layout.addRow("用法:", self.usage_edit)
        
        self.dosage_edit = QLineEdit()
        scroll_layout.addRow("用量:", self.dosage_edit)
        
        # 库存
        scroll_layout.addRow(QLabel("库存信息"))
        
        self.current_quantity_spin = QSpinBox()
        self.current_quantity_spin.setRange(0, 10000)
        scroll_layout.addRow("当前数量:", self.current_quantity_spin)
        
        self.minimum_quantity_spin = QSpinBox()
        self.minimum_quantity_spin.setRange(0, 1000)
        scroll_layout.addRow("最低预警量:", self.minimum_quantity_spin)
        
        # 其他信息
        scroll_layout.addRow(QLabel("其他信息"))
        
        self.indications_edit = QTextEdit()
        self.indications_edit.setMaximumHeight(80)
        scroll_layout.addRow("适应症:", self.indications_edit)
        
        self.contraindications_edit = QTextEdit()
        self.contraindications_edit.setMaximumHeight(80)
        scroll_layout.addRow("禁忌症:", self.contraindications_edit)
        
        self.precautions_edit = QTextEdit()
        self.precautions_edit.setMaximumHeight(80)
        scroll_layout.addRow("注意事项:", self.precautions_edit)
        
        self.storage_edit = QLineEdit()
        scroll_layout.addRow("储存条件:", self.storage_edit)
        
        self.notes_edit = QTextEdit()
        self.notes_edit.setMaximumHeight(80)
        scroll_layout.addRow("备注:", self.notes_edit)
        
        scroll.setWidget(scroll_widget)
        layout.addWidget(scroll)
        
        # 按钮
        button_layout = QHBoxLayout()
        button_layout.addStretch()
        
        save_btn = QPushButton("保存")
        save_btn.clicked.connect(self.save_medicine)
        button_layout.addWidget(save_btn)
        
        cancel_btn = QPushButton("取消")
        cancel_btn.clicked.connect(self.reject)
        button_layout.addWidget(cancel_btn)
        
        layout.addLayout(button_layout)
    
    def load_medicine_data(self):
        """加载药品数据"""
        medicine = self.db_manager.get_medicine(self.medicine_id)
        if medicine:
            self.name_edit.setText(medicine.get('name') or '')
            self.generic_name_edit.setText(medicine.get('generic_name') or '')
            self.manufacturer_edit.setText(medicine.get('manufacturer') or '')
            self.batch_number_edit.setText(medicine.get('batch_number') or '')
            
            # 设置有效期
            if medicine.get('expiry_date'):
                try:
                    date = QDate.fromString(str(medicine['expiry_date']), Qt.ISODate)
                    if date.isValid():
                        self.expiry_date_edit.setDate(date)
                except:
                    pass
            
            # 设置剂型
            dosage_form = medicine.get('dosage_form') or ''
            index = self.dosage_form_combo.findText(dosage_form)
            if index >= 0:
                self.dosage_form_combo.setCurrentIndex(index)
            
            self.specification_edit.setText(medicine.get('specification') or '')
            self.usage_edit.setText(medicine.get('usage') or '')
            self.dosage_edit.setText(medicine.get('dosage') or '')
            self.current_quantity_spin.setValue(medicine.get('current_quantity') or 0)
            self.minimum_quantity_spin.setValue(medicine.get('minimum_quantity') or 0)
            self.indications_edit.setPlainText(medicine.get('indications') or '')
            self.contraindications_edit.setPlainText(medicine.get('contraindications') or '')
            self.precautions_edit.setPlainText(medicine.get('precautions') or '')
            self.storage_edit.setText(medicine.get('storage_condition') or '')
            self.notes_edit.setPlainText(medicine.get('notes') or '')
    
    def save_medicine(self):
        """保存药品"""
        name = self.name_edit.text().strip()
        if not name:
            QMessageBox.warning(self, "提示", "请输入药品名称")
            return
        
        medicine_data = {
            'name': name,
            'generic_name': self.generic_name_edit.text().strip(),
            'manufacturer': self.manufacturer_edit.text().strip(),
            'batch_number': self.batch_number_edit.text().strip(),
            'expiry_date': self.expiry_date_edit.date().toString(Qt.ISODate),
            'dosage_form': self.dosage_form_combo.currentText(),
            'specification': self.specification_edit.text().strip(),
            'usage': self.usage_edit.text().strip(),
            'dosage': self.dosage_edit.text().strip(),
            'indications': self.indications_edit.toPlainText().strip(),
            'contraindications': self.contraindications_edit.toPlainText().strip(),
            'precautions': self.precautions_edit.toPlainText().strip(),
            'storage_condition': self.storage_edit.text().strip(),
            'current_quantity': self.current_quantity_spin.value(),
            'minimum_quantity': self.minimum_quantity_spin.value(),
            'notes': self.notes_edit.toPlainText().strip()
        }
        
        if self.medicine_id:
            # 更新
            if self.db_manager.update_medicine(self.medicine_id, medicine_data):
                self.accept()
            else:
                QMessageBox.warning(self, "失败", "更新药品信息失败")
        else:
            # 添加
            result = self.db_manager.add_medicine(medicine_data)
            if result > 0:
                self.accept()
            else:
                QMessageBox.warning(self, "失败", "添加药品失败")

class MemberDialog(QDialog):
    """成员信息对话框"""
    
    def __init__(self, db_manager: DatabaseManager, parent=None, member_id=None):
        super().__init__(parent)
        self.db_manager = db_manager
        self.member_id = member_id
        self.setWindowTitle("添加成员" if member_id is None else "编辑成员")
        self.setMinimumWidth(400)
        self.init_ui()
        
        if member_id:
            self.load_member_data()
    
    def init_ui(self):
        """初始化UI"""
        layout = QFormLayout(self)
        
        self.name_edit = QLineEdit()
        layout.addRow("姓名*:", self.name_edit)
        
        self.age_spin = QSpinBox()
        self.age_spin.setRange(0, 150)
        layout.addRow("年龄:", self.age_spin)
        
        self.gender_combo = QComboBox()
        self.gender_combo.addItems(["", "男", "女", "其他"])
        layout.addRow("性别:", self.gender_combo)
        
        self.phone_edit = QLineEdit()
        layout.addRow("电话:", self.phone_edit)
        
        self.email_edit = QLineEdit()
        layout.addRow("邮箱:", self.email_edit)
        
        self.notes_edit = QTextEdit()
        self.notes_edit.setMaximumHeight(100)
        layout.addRow("备注:", self.notes_edit)
        
        # 按钮
        button_layout = QHBoxLayout()
        button_layout.addStretch()
        
        save_btn = QPushButton("保存")
        save_btn.clicked.connect(self.save_member)
        button_layout.addWidget(save_btn)
        
        cancel_btn = QPushButton("取消")
        cancel_btn.clicked.connect(self.reject)
        button_layout.addWidget(cancel_btn)
        
        layout.addRow(button_layout)
    
    def load_member_data(self):
        """加载成员数据"""
        member = self.db_manager.get_member(self.member_id)
        if member:
            self.name_edit.setText(member.get('name') or '')
            self.age_spin.setValue(member.get('age') or 0)
            
            gender = member.get('gender') or ''
            index = self.gender_combo.findText(gender)
            if index >= 0:
                self.gender_combo.setCurrentIndex(index)
            
            self.phone_edit.setText(member.get('phone') or '')
            self.email_edit.setText(member.get('email') or '')
            self.notes_edit.setPlainText(member.get('notes') or '')
    
    def save_member(self):
        """保存成员"""
        name = self.name_edit.text().strip()
        if not name:
            QMessageBox.warning(self, "提示", "请输入姓名")
            return
        
        member_data = {
            'name': name,
            'age': self.age_spin.value() if self.age_spin.value() > 0 else None,
            'gender': self.gender_combo.currentText(),
            'phone': self.phone_edit.text().strip(),
            'email': self.email_edit.text().strip(),
            'notes': self.notes_edit.toPlainText().strip()
        }
        
        if self.member_id:
            # 更新
            if self.db_manager.update_member(self.member_id, member_data):
                self.accept()
            else:
                QMessageBox.warning(self, "失败", "更新成员信息失败")
        else:
            # 添加
            result = self.db_manager.add_member(member_data)
            if result > 0:
                self.accept()
            else:
                QMessageBox.warning(self, "失败", "添加成员失败")

class MedicationPlanDialog(QDialog):
    """用药计划对话框"""
    
    def __init__(self, db_manager: DatabaseManager, parent=None, plan_id=None):
        super().__init__(parent)
        self.db_manager = db_manager
        self.plan_id = plan_id
        self.setWindowTitle("添加用药计划" if plan_id is None else "编辑用药计划")
        self.setMinimumWidth(450)
        self.init_ui()
        
        if plan_id:
            self.load_plan_data()
    
    def init_ui(self):
        """初始化UI"""
        layout = QFormLayout(self)
        
        # 成员选择
        self.member_combo = QComboBox()
        self.member_combo.addItem("请选择成员", None)
        members = self.db_manager.get_all_members()
        for member in members:
            self.member_combo.addItem(member['name'], member['id'])
        layout.addRow("成员*:", self.member_combo)
        
        # 药品选择
        self.medicine_combo = QComboBox()
        self.medicine_combo.addItem("请选择药品", None)
        medicines = self.db_manager.get_all_medicines()
        for med in medicines:
            self.medicine_combo.addItem(med['name'], med['id'])
        layout.addRow("药品*:", self.medicine_combo)
        
        # 剂量
        dosage_layout = QHBoxLayout()
        self.dosage_spin = QSpinBox()
        self.dosage_spin.setRange(1, 100)
        self.dosage_spin.setValue(1)
        dosage_layout.addWidget(self.dosage_spin)
        
        self.dosage_unit_combo = QComboBox()
        self.dosage_unit_combo.addItems(["片", "粒", "颗", "袋", "毫升", "毫克"])
        dosage_layout.addWidget(self.dosage_unit_combo)
        layout.addRow("每次剂量:", dosage_layout)
        
        # 每日次数
        self.times_spin = QSpinBox()
        self.times_spin.setRange(1, 10)
        self.times_spin.setValue(1)
        layout.addRow("每日次数:", self.times_spin)
        
        # 时间建议
        self.time_advice_combo = QComboBox()
        self.time_advice_combo.addItems(["", "饭前", "饭后", "空腹", "睡前"])
        layout.addRow("时间建议:", self.time_advice_combo)
        
        # 日期范围
        self.start_date_edit = QDateEdit()
        self.start_date_edit.setCalendarPopup(True)
        self.start_date_edit.setDate(QDate.currentDate())
        layout.addRow("开始日期:", self.start_date_edit)
        
        self.end_date_edit = QDateEdit()
        self.end_date_edit.setCalendarPopup(True)
        self.end_date_edit.setDate(QDate.currentDate().addMonths(1))
        layout.addRow("结束日期:", self.end_date_edit)
        
        # 选项
        self.active_check = QCheckBox("启用计划")
        self.active_check.setChecked(True)
        layout.addRow(self.active_check)
        
        self.remind_check = QCheckBox("启用提醒")
        self.remind_check.setChecked(True)
        layout.addRow(self.remind_check)
        
        # 提醒时间
        self.reminder_times_group = QGroupBox("提醒时间")
        reminder_layout = QVBoxLayout(self.reminder_times_group)
        
        self.reminder_edits = []
        for i in range(3):
            time_edit = QTimeEdit()
            time_edit.setTime(QTime(8 + i * 4, 0))
            reminder_layout.addWidget(time_edit)
            self.reminder_edits.append(time_edit)
        
        layout.addRow(self.reminder_times_group)
        
        # 备注
        self.notes_edit = QTextEdit()
        self.notes_edit.setMaximumHeight(80)
        layout.addRow("备注:", self.notes_edit)
        
        # 按钮
        button_layout = QHBoxLayout()
        button_layout.addStretch()
        
        save_btn = QPushButton("保存")
        save_btn.clicked.connect(self.save_plan)
        button_layout.addWidget(save_btn)
        
        cancel_btn = QPushButton("取消")
        cancel_btn.clicked.connect(self.reject)
        button_layout.addWidget(cancel_btn)
        
        layout.addRow(button_layout)
    
    def load_plan_data(self):
        """加载计划数据"""
        plan = self.db_manager.get_plan(self.plan_id)
        if plan:
            # 设置成员
            member_id = plan.get('member_id')
            for i in range(self.member_combo.count()):
                if self.member_combo.itemData(i) == member_id:
                    self.member_combo.setCurrentIndex(i)
                    break
            
            # 设置药品
            medicine_id = plan.get('medicine_id')
            for i in range(self.medicine_combo.count()):
                if self.medicine_combo.itemData(i) == medicine_id:
                    self.medicine_combo.setCurrentIndex(i)
                    break
            
            self.dosage_spin.setValue(plan.get('dosage_per_time') or 1)
            
            unit = plan.get('dosage_unit') or '片'
            index = self.dosage_unit_combo.findText(unit)
            if index >= 0:
                self.dosage_unit_combo.setCurrentIndex(index)
            
            self.times_spin.setValue(plan.get('times_per_day') or 1)
            
            time_advice = plan.get('time_advice') or ''
            index = self.time_advice_combo.findText(time_advice)
            if index >= 0:
                self.time_advice_combo.setCurrentIndex(index)
            
            if plan.get('start_date'):
                date = QDate.fromString(str(plan['start_date']), Qt.ISODate)
                if date.isValid():
                    self.start_date_edit.setDate(date)
            
            if plan.get('end_date'):
                date = QDate.fromString(str(plan['end_date']), Qt.ISODate)
                if date.isValid():
                    self.end_date_edit.setDate(date)
            
            self.active_check.setChecked(plan.get('is_active', True))
            self.remind_check.setChecked(plan.get('remind_me', True))
            self.notes_edit.setPlainText(plan.get('notes') or '')
    
    def save_plan(self):
        """保存计划"""
        member_id = self.member_combo.currentData()
        medicine_id = self.medicine_combo.currentData()
        
        if member_id is None:
            QMessageBox.warning(self, "提示", "请选择成员")
            return
        
        if medicine_id is None:
            QMessageBox.warning(self, "提示", "请选择药品")
            return
        
        plan_data = {
            'member_id': member_id,
            'medicine_id': medicine_id,
            'dosage_per_time': self.dosage_spin.value(),
            'dosage_unit': self.dosage_unit_combo.currentText(),
            'times_per_day': self.times_spin.value(),
            'time_advice': self.time_advice_combo.currentText(),
            'start_date': self.start_date_edit.date().toString(Qt.ISODate),
            'end_date': self.end_date_edit.date().toString(Qt.ISODate),
            'is_active': 1 if self.active_check.isChecked() else 0,
            'remind_me': 1 if self.remind_check.isChecked() else 0,
            'notes': self.notes_edit.toPlainText().strip()
        }
        
        if self.plan_id:
            # 更新
            if self.db_manager.update_medication_plan(self.plan_id, plan_data):
                # 更新提醒时间
                self.accept()
            else:
                QMessageBox.warning(self, "失败", "更新用药计划失败")
        else:
            # 添加
            result = self.db_manager.add_medication_plan(plan_data)
            if result > 0:
                # 添加提醒配置
                if self.remind_check.isChecked():
                    for time_edit in self.reminder_edits[:self.times_spin.value()]:
                        reminder_data = {
                            'plan_id': result,
                            'remind_time': time_edit.time().toString("HH:mm"),
                            'is_enabled': 1,
                            'sound_enabled': 1,
                            'popup_enabled': 1
                        }
                        self.db_manager.add_reminder(reminder_data)
                self.accept()
            else:
                QMessageBox.warning(self, "失败", "添加用药计划失败")
