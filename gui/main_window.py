"""
主窗口类 - 重构版本
遵循严格的分层架构：UI层只负责展示和用户交互，所有业务逻辑通过服务层处理
"""
import sys
import os
from datetime import datetime
from PyQt5.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QTabWidget, QStatusBar,
    QMessageBox, QDialog, QFormLayout, QLineEdit,
    QSpinBox, QComboBox, QDateEdit, QTextEdit,
    QTableWidget, QTableWidgetItem, QHeaderView,
    QFrame, QGroupBox, QCheckBox,
    QTimeEdit, QScrollArea
)
from PyQt5.QtCore import Qt, QTimer, QDate, QTime
from PyQt5.QtGui import QFont, QPixmap

from database.db_manager import DatabaseManager
from utils.config import Config
from utils.utils import get_days_until_expiry
from services.service_factory import get_service_factory
from models import Medicine, FamilyMember, MedicationPlan, MedicationRecord, Reminder


class MainWindow(QMainWindow):
    """主窗口类 - 重构版本"""
    
    def __init__(self, db_manager: DatabaseManager, config: Config):
        super().__init__()
        self.db_manager = db_manager  # 保留引用，用于向后兼容
        self.config = config
        
        # 获取服务工厂和服务实例
        self.service_factory = get_service_factory()
        self.medicine_service = self.service_factory.medicine_service
        self.member_service = self.service_factory.member_service
        self.plan_service = self.service_factory.plan_service
        self.reminder_service = self.service_factory.reminder_service
        self.record_service = self.service_factory.record_service
        self.report_service = self.service_factory.report_service
        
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
        self.setWindowTitle("智能药箱管家")
        self.setMinimumSize(1200, 800)
        self.resize(1200, 800)
        
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        main_layout = QVBoxLayout(central_widget)
        main_layout.setContentsMargins(10, 10, 10, 10)
        main_layout.setSpacing(10)
        
        header_layout = QHBoxLayout()
        
        title_label = QLabel("智能药箱管家")
        title_font = QFont()
        title_font.setPointSize(20)
        title_font.setBold(True)
        title_label.setFont(title_font)
        header_layout.addWidget(title_label)
        
        header_layout.addStretch()
        
        self.time_label = QLabel()
        time_font = QFont()
        time_font.setPointSize(12)
        self.time_label.setFont(time_font)
        self.update_time()
        header_layout.addWidget(self.time_label)
        
        time_timer = QTimer(self)
        time_timer.timeout.connect(self.update_time)
        time_timer.start(1000)
        
        main_layout.addLayout(header_layout)
        
        self.tab_widget = QTabWidget()
        self.tab_widget.setFont(QFont("Microsoft YaHei", 10))
        
        self.create_dashboard_tab()
        self.create_medicines_tab()
        self.create_family_tab()
        self.create_medication_plans_tab()
        self.create_history_tab()
        self.create_ocr_tab()
        self.create_cv_tab()
        self.create_settings_tab()
        
        main_layout.addWidget(self.tab_widget)
        
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.status_bar.showMessage("就绪")
    
    def update_time(self):
        """更新时间显示"""
        current_time = datetime.now().strftime("%Y年%m月%d日 %H:%M:%S")
        self.time_label.setText(current_time)
    
    def create_dashboard_tab(self):
        """创建仪表盘标签页"""
        dashboard_widget = QWidget()
        layout = QVBoxLayout(dashboard_widget)
        layout.setSpacing(20)
        
        stats_group = QGroupBox("今日概览")
        stats_layout = QHBoxLayout(stats_group)
        stats_layout.setSpacing(30)
        
        self.reminder_count_label = self.create_stat_card(
            "今日待提醒", "0", "#FF6B6B"
        )
        stats_layout.addWidget(self.reminder_count_label)
        
        self.expiring_count_label = self.create_stat_card(
            "即将过期", "0", "#FFA94D"
        )
        stats_layout.addWidget(self.expiring_count_label)
        
        self.member_count_label = self.create_stat_card(
            "家庭成员", "0", "#4DABF7"
        )
        stats_layout.addWidget(self.member_count_label)
        
        self.plan_count_label = self.create_stat_card(
            "用药计划", "0", "#69DB7C"
        )
        stats_layout.addWidget(self.plan_count_label)
        
        stats_layout.addStretch()
        layout.addWidget(stats_group)
        
        expiring_group = QGroupBox("即将过期药品提醒")
        expiring_layout = QVBoxLayout(expiring_group)
        
        self.expiring_table = QTableWidget()
        self.expiring_table.setColumnCount(4)
        self.expiring_table.setHorizontalHeaderLabels(["药品名称", "过期日期", "剩余天数", "状态"])
        self.expiring_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.expiring_table.setAlternatingRowColors(True)
        expiring_layout.addWidget(self.expiring_table)
        
        layout.addWidget(expiring_group)
        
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
        """加载仪表盘数据 - 使用服务层"""
        # 使用服务层获取数据
        members = self.member_service.get_all()
        active_plans = self.plan_service.get_all_active()
        expiring_meds = self.medicine_service.get_expiring_medicines(30)
        
        # 更新统计卡片
        self._update_stat_card(self.member_count_label, str(len(members)), "家庭成员")
        self._update_stat_card(self.plan_count_label, str(len(active_plans)), "用药计划")
        self._update_stat_card(self.expiring_count_label, str(len(expiring_meds)), "即将过期")
        
        # 获取提醒数量
        enabled_reminders = self.reminder_service.get_all_enabled()
        self._update_stat_card(self.reminder_count_label, str(len(enabled_reminders)), "今日待提醒")
        
        # 填充即将过期药品表格
        self._fill_expiring_table(expiring_meds)
        
        # 填充今日用药计划表格
        self._fill_plans_table(active_plans)
    
    def _update_stat_card(self, card: QFrame, value: str, title: str):
        """更新统计卡片的值"""
        for i in range(card.layout().count()):
            widget = card.layout().itemAt(i).widget()
            if widget and isinstance(widget, QLabel):
                if i == 0:
                    widget.setText(value)
                else:
                    widget.setText(title)
    
    def _fill_expiring_table(self, medicines: list):
        """填充即将过期药品表格"""
        self.expiring_table.setRowCount(len(medicines))
        for row, med in enumerate(medicines):
            if isinstance(med, Medicine):
                name = med.name
                expiry_date = med.expiry_date.isoformat() if med.expiry_date else ''
                days = med.days_until_expiry
            else:
                name = med.get('name', '')
                expiry_date = str(med.get('expiry_date', ''))
                days = get_days_until_expiry(med.get('expiry_date'))
            
            self.expiring_table.setItem(row, 0, QTableWidgetItem(str(name)))
            self.expiring_table.setItem(row, 1, QTableWidgetItem(str(expiry_date)))
            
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
    
    def _fill_plans_table(self, plans: list):
        """填充用药计划表格"""
        self.today_plans_table.setRowCount(len(plans))
        for row, plan in enumerate(plans):
            if isinstance(plan, MedicationPlan):
                member_name = plan.member_name or ''
                medicine_name = plan.medicine_name or ''
                dosage = plan.display_dosage
                time_advice = plan.time_advice or "无"
                status = plan.status_text
                is_active = plan.is_active
            else:
                member_name = plan.get('member_name', '')
                medicine_name = plan.get('medicine_name', '')
                dosage = f"{plan.get('dosage_per_time', '-')} {plan.get('dosage_unit', '')}"
                time_advice = plan.get('time_advice', "无")
                status = "进行中" if plan.get('is_active') else "已停用"
                is_active = plan.get('is_active', True)
            
            self.today_plans_table.setItem(row, 0, QTableWidgetItem(str(member_name)))
            self.today_plans_table.setItem(row, 1, QTableWidgetItem(str(medicine_name)))
            self.today_plans_table.setItem(row, 2, QTableWidgetItem(dosage))
            self.today_plans_table.setItem(row, 3, QTableWidgetItem(time_advice))
            self.today_plans_table.setItem(row, 4, QTableWidgetItem(status))
    
    def create_medicines_tab(self):
        """创建药品管理标签页"""
        medicines_widget = QWidget()
        layout = QVBoxLayout(medicines_widget)
        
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
        
        search_label = QLabel("搜索:")
        toolbar_layout.addWidget(search_label)
        
        self.medicine_search = QLineEdit()
        self.medicine_search.setPlaceholderText("输入药品名称搜索...")
        self.medicine_search.setMaximumWidth(200)
        self.medicine_search.textChanged.connect(self.search_medicines)
        toolbar_layout.addWidget(self.medicine_search)
        
        layout.addLayout(toolbar_layout)
        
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
        """加载药品列表 - 使用服务层"""
        if medicines is None:
            medicines = self.medicine_service.get_all()
        
        self.medicines_table.setRowCount(len(medicines))
        for row, med in enumerate(medicines):
            if isinstance(med, Medicine):
                med_id = med.id
                name = med.name
                generic_name = med.generic_name or ''
                manufacturer = med.manufacturer or ''
                expiry_date = med.expiry_date.isoformat() if med.expiry_date else ''
                current_quantity = med.current_quantity
                specification = med.specification or ''
                dosage_form = med.dosage_form or ''
            else:
                med_id = med.get('id')
                name = med.get('name', '')
                generic_name = med.get('generic_name', '')
                manufacturer = med.get('manufacturer', '')
                expiry_date = str(med.get('expiry_date', ''))
                current_quantity = med.get('current_quantity', 0)
                specification = med.get('specification', '')
                dosage_form = med.get('dosage_form', '')
            
            self.medicines_table.setItem(row, 0, QTableWidgetItem(str(med_id)))
            self.medicines_table.setItem(row, 1, QTableWidgetItem(str(name)))
            self.medicines_table.setItem(row, 2, QTableWidgetItem(str(generic_name)))
            self.medicines_table.setItem(row, 3, QTableWidgetItem(str(manufacturer)))
            self.medicines_table.setItem(row, 4, QTableWidgetItem(str(expiry_date)))
            self.medicines_table.setItem(row, 5, QTableWidgetItem(str(current_quantity)))
            self.medicines_table.setItem(row, 6, QTableWidgetItem(str(specification)))
            self.medicines_table.setItem(row, 7, QTableWidgetItem(str(dosage_form)))
    
    def search_medicines(self, keyword):
        """搜索药品 - 使用服务层"""
        if keyword.strip():
            medicines = self.medicine_service.search(keyword)
            self.load_medicines_table(medicines)
        else:
            self.load_medicines_table()
    
    def show_add_medicine_dialog(self):
        """显示添加药品对话框"""
        dialog = MedicineDialog(self.medicine_service, self)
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
        
        medicine_id_item = self.medicines_table.item(current_row, 0)
        if medicine_id_item:
            medicine_id = int(medicine_id_item.text())
            dialog = MedicineDialog(self.medicine_service, self, medicine_id)
            if dialog.exec_() == QDialog.Accepted:
                self.load_medicines_table()
                self.load_dashboard_data()
                self.status_bar.showMessage("药品信息更新成功")
    
    def delete_selected_medicine(self):
        """删除选中的药品 - 使用服务层"""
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
            if self.medicine_service.delete(medicine_id):
                self.load_medicines_table()
                self.load_dashboard_data()
                self.status_bar.showMessage("药品删除成功")
            else:
                QMessageBox.warning(self, "删除失败", "无法删除该药品，可能存在关联的用药计划")
    
    def create_family_tab(self):
        """创建家庭成员标签页"""
        family_widget = QWidget()
        layout = QVBoxLayout(family_widget)
        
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
        """加载成员列表 - 使用服务层"""
        members = self.member_service.get_all()
        self.members_table.setRowCount(len(members))
        for row, member in enumerate(members):
            if isinstance(member, FamilyMember):
                member_id = member.id
                name = member.name
                age = member.age or ''
                gender = member.gender or ''
                phone = member.phone or ''
                email = member.email or ''
            else:
                member_id = member.get('id')
                name = member.get('name', '')
                age = member.get('age', '')
                gender = member.get('gender', '')
                phone = member.get('phone', '')
                email = member.get('email', '')
            
            self.members_table.setItem(row, 0, QTableWidgetItem(str(member_id)))
            self.members_table.setItem(row, 1, QTableWidgetItem(str(name)))
            self.members_table.setItem(row, 2, QTableWidgetItem(str(age)))
            self.members_table.setItem(row, 3, QTableWidgetItem(str(gender)))
            self.members_table.setItem(row, 4, QTableWidgetItem(str(phone)))
            self.members_table.setItem(row, 5, QTableWidgetItem(str(email)))
    
    def show_add_member_dialog(self):
        """显示添加成员对话框"""
        dialog = MemberDialog(self.member_service, self)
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
        dialog = MemberDialog(self.member_service, self, member_id)
        if dialog.exec_() == QDialog.Accepted:
            self.load_members_table()
            self.load_dashboard_data()
            self.status_bar.showMessage("成员信息更新成功")
    
    def delete_selected_member(self):
        """删除选中的成员 - 使用服务层"""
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
            if self.member_service.delete(member_id):
                self.load_members_table()
                self.load_dashboard_data()
                self.status_bar.showMessage("成员删除成功")
            else:
                QMessageBox.warning(self, "删除失败", "无法删除该成员，可能存在关联的用药计划")
    
    def create_medication_plans_tab(self):
        """创建用药计划标签页"""
        plans_widget = QWidget()
        layout = QVBoxLayout(plans_widget)
        
        toolbar_layout = QHBoxLayout()
        
        add_btn = QPushButton("添加计划")
        add_btn.clicked.connect(self.show_add_plan_dialog)
        toolbar_layout.addWidget(add_btn)
        
        edit_btn = QPushButton("编辑计划")
        edit_btn.clicked.connect(self.edit_selected_plan)
        toolbar_layout.addWidget(edit_btn)
        
        toolbar_layout.addStretch()
        layout.addLayout(toolbar_layout)
        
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
        """加载用药计划列表 - 使用服务层"""
        plans = self.plan_service.get_all_active()
        self.plans_table.setRowCount(len(plans))
        for row, plan in enumerate(plans):
            if isinstance(plan, MedicationPlan):
                plan_id = plan.id
                member_name = plan.member_name or ''
                medicine_name = plan.medicine_name or ''
                dosage = plan.display_dosage
                times_per_day = plan.times_per_day or '-'
                time_advice = plan.time_advice or ''
                start_date = plan.start_date.isoformat() if plan.start_date else ''
                status = plan.status_text
                is_active = plan.is_active
            else:
                plan_id = plan.get('id')
                member_name = plan.get('member_name', '')
                medicine_name = plan.get('medicine_name', '')
                dosage = f"{plan.get('dosage_per_time', '-')} {plan.get('dosage_unit', '')}"
                times_per_day = plan.get('times_per_day', '-')
                time_advice = plan.get('time_advice', '')
                start_date = str(plan.get('start_date', ''))
                status = "进行中" if plan.get('is_active') else "已停用"
                is_active = plan.get('is_active', True)
            
            self.plans_table.setItem(row, 0, QTableWidgetItem(str(plan_id)))
            self.plans_table.setItem(row, 1, QTableWidgetItem(str(member_name)))
            self.plans_table.setItem(row, 2, QTableWidgetItem(str(medicine_name)))
            self.plans_table.setItem(row, 3, QTableWidgetItem(dosage))
            self.plans_table.setItem(row, 4, QTableWidgetItem(str(times_per_day)))
            self.plans_table.setItem(row, 5, QTableWidgetItem(time_advice))
            self.plans_table.setItem(row, 6, QTableWidgetItem(str(start_date)))
            
            status_item = QTableWidgetItem(status)
            if is_active:
                status_item.setForeground(Qt.darkGreen)
            else:
                status_item.setForeground(Qt.gray)
            self.plans_table.setItem(row, 7, status_item)
    
    def show_add_plan_dialog(self):
        """显示添加计划对话框"""
        dialog = MedicationPlanDialog(
            self.plan_service, 
            self.member_service, 
            self.medicine_service, 
            self
        )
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
        dialog = MedicationPlanDialog(
            self.plan_service, 
            self.member_service, 
            self.medicine_service, 
            self, 
            plan_id
        )
        if dialog.exec_() == QDialog.Accepted:
            self.load_plans_table()
            self.load_dashboard_data()
            self.status_bar.showMessage("用药计划更新成功")
    
    def create_history_tab(self):
        """创建用药历史标签页"""
        history_widget = QWidget()
        layout = QVBoxLayout(history_widget)
        
        toolbar_layout = QHBoxLayout()
        
        refresh_btn = QPushButton("刷新")
        refresh_btn.clicked.connect(self.load_history_table)
        toolbar_layout.addWidget(refresh_btn)
        
        toolbar_layout.addStretch()
        layout.addLayout(toolbar_layout)
        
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
        """加载用药历史记录 - 使用服务层"""
        records = self.record_service.get_history(limit=100)
        self.history_table.setRowCount(len(records))
        for row, record in enumerate(records):
            if isinstance(record, MedicationRecord):
                member_name = record.member_name or ''
                medicine_name = record.medicine_name or ''
                dosage = record.display_dosage
                taken_at = record.taken_at.isoformat() if record.taken_at else ''
                skipped = "是" if record.is_skipped else "否"
                late = "是" if record.is_late else "否"
                notes = record.notes or ''
            else:
                member_name = record.get('member_name', '')
                medicine_name = record.get('medicine_name', '')
                dosage = f"{record.get('dosage_taken', '-')} {record.get('dosage_unit', '')}"
                taken_at = str(record.get('taken_at', ''))
                skipped = "是" if record.get('is_skipped') else "否"
                late = "是" if record.get('is_late') else "否"
                notes = record.get('notes', '')
            
            self.history_table.setItem(row, 0, QTableWidgetItem(str(member_name)))
            self.history_table.setItem(row, 1, QTableWidgetItem(str(medicine_name)))
            self.history_table.setItem(row, 2, QTableWidgetItem(dosage))
            self.history_table.setItem(row, 3, QTableWidgetItem(str(taken_at)))
            self.history_table.setItem(row, 4, QTableWidgetItem(skipped))
            self.history_table.setItem(row, 5, QTableWidgetItem(late))
            self.history_table.setItem(row, 6, QTableWidgetItem(str(notes)))
    
    def create_ocr_tab(self):
        """创建OCR标签页"""
        from gui.ocr_dialog import OCRWidget
        self.ocr_widget = OCRWidget(self.db_manager, self)
        self.tab_widget.addTab(self.ocr_widget, "OCR识别")
    
    def create_cv_tab(self):
        """创建CV识别标签页"""
        from gui.cv_dialog import CVWidget
        self.cv_widget = CVWidget(self.db_manager, self)
        self.tab_widget.addTab(self.cv_widget, "药品识别")
    
    def create_settings_tab(self):
        """创建设置标签页"""
        settings_widget = QWidget()
        layout = QVBoxLayout(settings_widget)
        
        ocr_group = QGroupBox("OCR设置")
        ocr_layout = QFormLayout(ocr_group)
        
        self.tesseract_path_edit = QLineEdit()
        self.tesseract_path_edit.setPlaceholderText("Tesseract可执行文件路径（可选）")
        ocr_layout.addRow("Tesseract路径:", self.tesseract_path_edit)
        
        layout.addWidget(ocr_group)
        
        reminder_group = QGroupBox("提醒设置")
        reminder_layout = QFormLayout(reminder_group)
        
        self.sound_check = QCheckBox("启用声音提醒")
        self.sound_check.setChecked(self.config.get('reminder_sound', True))
        reminder_layout.addRow(self.sound_check)
        
        self.popup_check = QCheckBox("启用弹窗提醒")
        self.popup_check.setChecked(self.config.get('reminder_popup', True))
        reminder_layout.addRow(self.popup_check)
        
        layout.addWidget(reminder_group)
        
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
    
    def check_reminders(self):
        """检查提醒 - 使用服务层"""
        reminders = self.reminder_service.get_all_enabled()
        current_time = QTime.currentTime()
        current_time_str = current_time.toString("HH:mm")
        
        for reminder in reminders:
            if isinstance(reminder, Reminder):
                remind_time = reminder.remind_time
                reminder_id = reminder.id
                member_name = reminder.member_name or '用户'
                medicine_name = reminder.medicine_name or '药品'
                dosage = reminder.dosage_per_time or 1
                unit = reminder.dosage_unit or '片'
                last_reminded = reminder.last_reminded_at
            else:
                remind_time = reminder.get('remind_time')
                reminder_id = reminder.get('id')
                member_name = reminder.get('member_name', '用户')
                medicine_name = reminder.get('medicine_name', '药品')
                dosage = reminder.get('dosage_per_time', 1)
                unit = reminder.get('dosage_unit', '片')
                last_reminded = reminder.get('last_reminded_at')
            
            if remind_time and current_time_str.startswith(remind_time[:5]):
                if last_reminded:
                    today_str = datetime.now().strftime("%Y-%m-%d")
                    if today_str in str(last_reminded):
                        continue
                
                self.show_reminder_popup(member_name, medicine_name, dosage, unit)
                self.reminder_service.update_reminded_time(reminder_id)
    
    def show_reminder_popup(self, member_name: str, medicine_name: str, dosage: int, unit: str):
        """显示提醒弹窗"""
        msg = QMessageBox(self)
        msg.setIcon(QMessageBox.Information)
        msg.setWindowTitle("用药提醒")
        
        msg.setText(f"【{member_name}】请服用【{medicine_name}】\n\n"
                   f"剂量: {dosage} {unit}\n"
                   f"时间: {datetime.now().strftime('%H:%M')}")
        
        msg.setStandardButtons(QMessageBox.Ok)
        
        if self.config.get('reminder_sound', True):
            try:
                import winsound
                winsound.MessageBeep()
            except:
                pass
        
        msg.exec_()


class MedicineDialog(QDialog):
    """药品信息对话框 - 重构版本，使用服务层"""
    
    def __init__(self, medicine_service, parent=None, medicine_id=None):
        super().__init__(parent)
        self.medicine_service = medicine_service
        self.medicine_id = medicine_id
        self.setWindowTitle("添加药品" if medicine_id is None else "编辑药品")
        self.setMinimumSize(500, 600)
        self.init_ui()
        
        if medicine_id:
            self.load_medicine_data()
    
    def init_ui(self):
        """初始化UI"""
        layout = QVBoxLayout(self)
        
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll_widget = QWidget()
        scroll_layout = QFormLayout(scroll_widget)
        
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
        
        self.expiry_date_edit = QDateEdit()
        self.expiry_date_edit.setCalendarPopup(True)
        self.expiry_date_edit.setDate(QDate.currentDate().addYears(1))
        scroll_layout.addRow("有效期*:", self.expiry_date_edit)
        
        self.dosage_form_combo = QComboBox()
        self.dosage_form_combo.addItems(["", "片剂", "胶囊", "颗粒", "口服液", "注射剂", "外用", "其他"])
        scroll_layout.addRow("剂型:", self.dosage_form_combo)
        
        self.specification_edit = QLineEdit()
        scroll_layout.addRow("规格:", self.specification_edit)
        
        scroll_layout.addRow(QLabel("用法用量"))
        
        self.usage_edit = QLineEdit()
        scroll_layout.addRow("用法:", self.usage_edit)
        
        self.dosage_edit = QLineEdit()
        scroll_layout.addRow("用量:", self.dosage_edit)
        
        scroll_layout.addRow(QLabel("库存信息"))
        
        self.current_quantity_spin = QSpinBox()
        self.current_quantity_spin.setRange(0, 10000)
        scroll_layout.addRow("当前数量:", self.current_quantity_spin)
        
        self.minimum_quantity_spin = QSpinBox()
        self.minimum_quantity_spin.setRange(0, 1000)
        scroll_layout.addRow("最低预警量:", self.minimum_quantity_spin)
        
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
        """加载药品数据 - 使用服务层"""
        medicine = self.medicine_service.get_by_id(self.medicine_id)
        if medicine:
            if isinstance(medicine, Medicine):
                self.name_edit.setText(medicine.name or '')
                self.generic_name_edit.setText(medicine.generic_name or '')
                self.manufacturer_edit.setText(medicine.manufacturer or '')
                self.batch_number_edit.setText(medicine.batch_number or '')
                
                if medicine.expiry_date:
                    qdate = QDate(medicine.expiry_date.year, medicine.expiry_date.month, medicine.expiry_date.day)
                    self.expiry_date_edit.setDate(qdate)
                
                dosage_form = medicine.dosage_form or ''
                index = self.dosage_form_combo.findText(dosage_form)
                if index >= 0:
                    self.dosage_form_combo.setCurrentIndex(index)
                
                self.specification_edit.setText(medicine.specification or '')
                self.usage_edit.setText(medicine.usage or '')
                self.dosage_edit.setText(medicine.dosage or '')
                self.current_quantity_spin.setValue(medicine.current_quantity or 0)
                self.minimum_quantity_spin.setValue(medicine.minimum_quantity or 0)
                self.indications_edit.setPlainText(medicine.indications or '')
                self.contraindications_edit.setPlainText(medicine.contraindications or '')
                self.precautions_edit.setPlainText(medicine.precautions or '')
                self.storage_edit.setText(medicine.storage_condition or '')
                self.notes_edit.setPlainText(medicine.notes or '')
            else:
                self.name_edit.setText(medicine.get('name', ''))
                self.generic_name_edit.setText(medicine.get('generic_name', ''))
                self.manufacturer_edit.setText(medicine.get('manufacturer', ''))
                self.batch_number_edit.setText(medicine.get('batch_number', ''))
    
    def save_medicine(self):
        """保存药品 - 使用服务层"""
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
            if self.medicine_service.update_by_dict(self.medicine_id, medicine_data):
                self.accept()
            else:
                QMessageBox.warning(self, "失败", "更新药品信息失败")
        else:
            result = self.medicine_service.create_from_dict(medicine_data)
            if result > 0:
                self.accept()
            else:
                QMessageBox.warning(self, "失败", "添加药品失败")


class MemberDialog(QDialog):
    """成员信息对话框 - 重构版本，使用服务层"""
    
    def __init__(self, member_service, parent=None, member_id=None):
        super().__init__(parent)
        self.member_service = member_service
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
        """加载成员数据 - 使用服务层"""
        member = self.member_service.get_by_id(self.member_id)
        if member:
            if isinstance(member, FamilyMember):
                self.name_edit.setText(member.name or '')
                self.age_spin.setValue(member.age or 0)
                
                gender = member.gender or ''
                index = self.gender_combo.findText(gender)
                if index >= 0:
                    self.gender_combo.setCurrentIndex(index)
                
                self.phone_edit.setText(member.phone or '')
                self.email_edit.setText(member.email or '')
                self.notes_edit.setPlainText(member.notes or '')
    
    def save_member(self):
        """保存成员 - 使用服务层"""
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
            if self.member_service.update_by_dict(self.member_id, member_data):
                self.accept()
            else:
                QMessageBox.warning(self, "失败", "更新成员信息失败")
        else:
            result = self.member_service.create_from_dict(member_data)
            if result > 0:
                self.accept()
            else:
                QMessageBox.warning(self, "失败", "添加成员失败")


class MedicationPlanDialog(QDialog):
    """用药计划对话框 - 重构版本，使用服务层"""
    
    def __init__(self, plan_service, member_service, medicine_service, 
                 parent=None, plan_id=None):
        super().__init__(parent)
        self.plan_service = plan_service
        self.member_service = member_service
        self.medicine_service = medicine_service
        self.plan_id = plan_id
        self.setWindowTitle("添加用药计划" if plan_id is None else "编辑用药计划")
        self.setMinimumWidth(450)
        self.init_ui()
        
        if plan_id:
            self.load_plan_data()
    
    def init_ui(self):
        """初始化UI"""
        layout = QFormLayout(self)
        
        self.member_combo = QComboBox()
        self.member_combo.addItem("请选择成员", None)
        members = self.member_service.get_all()
        for member in members:
            if isinstance(member, FamilyMember):
                self.member_combo.addItem(member.name, member.id)
            else:
                self.member_combo.addItem(member.get('name', ''), member.get('id'))
        layout.addRow("成员*:", self.member_combo)
        
        self.medicine_combo = QComboBox()
        self.medicine_combo.addItem("请选择药品", None)
        medicines = self.medicine_service.get_all()
        for med in medicines:
            if isinstance(med, Medicine):
                self.medicine_combo.addItem(med.name, med.id)
            else:
                self.medicine_combo.addItem(med.get('name', ''), med.get('id'))
        layout.addRow("药品*:", self.medicine_combo)
        
        dosage_layout = QHBoxLayout()
        self.dosage_spin = QSpinBox()
        self.dosage_spin.setRange(1, 100)
        self.dosage_spin.setValue(1)
        dosage_layout.addWidget(self.dosage_spin)
        
        self.dosage_unit_combo = QComboBox()
        self.dosage_unit_combo.addItems(["片", "粒", "颗", "袋", "毫升", "毫克"])
        dosage_layout.addWidget(self.dosage_unit_combo)
        layout.addRow("每次剂量:", dosage_layout)
        
        self.times_spin = QSpinBox()
        self.times_spin.setRange(1, 10)
        self.times_spin.setValue(1)
        layout.addRow("每日次数:", self.times_spin)
        
        self.time_advice_combo = QComboBox()
        self.time_advice_combo.addItems(["", "饭前", "饭后", "空腹", "睡前"])
        layout.addRow("时间建议:", self.time_advice_combo)
        
        self.start_date_edit = QDateEdit()
        self.start_date_edit.setCalendarPopup(True)
        self.start_date_edit.setDate(QDate.currentDate())
        layout.addRow("开始日期:", self.start_date_edit)
        
        self.end_date_edit = QDateEdit()
        self.end_date_edit.setCalendarPopup(True)
        self.end_date_edit.setDate(QDate.currentDate().addMonths(1))
        layout.addRow("结束日期:", self.end_date_edit)
        
        self.active_check = QCheckBox("启用计划")
        self.active_check.setChecked(True)
        layout.addRow(self.active_check)
        
        self.remind_check = QCheckBox("启用提醒")
        self.remind_check.setChecked(True)
        layout.addRow(self.remind_check)
        
        self.reminder_times_group = QGroupBox("提醒时间")
        reminder_layout = QVBoxLayout(self.reminder_times_group)
        
        self.reminder_edits = []
        for i in range(3):
            time_edit = QTimeEdit()
            time_edit.setTime(QTime(8 + i * 4, 0))
            reminder_layout.addWidget(time_edit)
            self.reminder_edits.append(time_edit)
        
        layout.addRow(self.reminder_times_group)
        
        self.notes_edit = QTextEdit()
        self.notes_edit.setMaximumHeight(80)
        layout.addRow("备注:", self.notes_edit)
        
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
        """加载计划数据 - 使用服务层"""
        plan = self.plan_service.get_by_id(self.plan_id)
        if plan:
            if isinstance(plan, MedicationPlan):
                member_id = plan.member_id
                for i in range(self.member_combo.count()):
                    if self.member_combo.itemData(i) == member_id:
                        self.member_combo.setCurrentIndex(i)
                        break
                
                medicine_id = plan.medicine_id
                for i in range(self.medicine_combo.count()):
                    if self.medicine_combo.itemData(i) == medicine_id:
                        self.medicine_combo.setCurrentIndex(i)
                        break
                
                self.dosage_spin.setValue(plan.dosage_per_time or 1)
                
                unit = plan.dosage_unit or '片'
                index = self.dosage_unit_combo.findText(unit)
                if index >= 0:
                    self.dosage_unit_combo.setCurrentIndex(index)
                
                self.times_spin.setValue(plan.times_per_day or 1)
                
                time_advice = plan.time_advice or ''
                index = self.time_advice_combo.findText(time_advice)
                if index >= 0:
                    self.time_advice_combo.setCurrentIndex(index)
                
                if plan.start_date:
                    qdate = QDate(plan.start_date.year, plan.start_date.month, plan.start_date.day)
                    self.start_date_edit.setDate(qdate)
                
                if plan.end_date:
                    qdate = QDate(plan.end_date.year, plan.end_date.month, plan.end_date.day)
                    self.end_date_edit.setDate(qdate)
                
                self.active_check.setChecked(plan.is_active)
                self.remind_check.setChecked(plan.remind_me)
                self.notes_edit.setPlainText(plan.notes or '')
    
    def save_plan(self):
        """保存计划 - 使用服务层"""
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
        
        reminder_times = [
            time_edit.time().toString("HH:mm") 
            for time_edit in self.reminder_edits[:self.times_spin.value()]
        ] if self.remind_check.isChecked() else None
        
        if self.plan_id:
            if self.plan_service.update_by_dict(self.plan_id, plan_data):
                self.accept()
            else:
                QMessageBox.warning(self, "失败", "更新用药计划失败")
        else:
            result = self.plan_service.create_from_dict(plan_data, reminder_times)
            if result > 0:
                self.accept()
            else:
                QMessageBox.warning(self, "失败", "添加用药计划失败")
