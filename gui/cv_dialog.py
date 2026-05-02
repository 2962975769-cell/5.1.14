import os
from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QFileDialog, QGroupBox, QMessageBox,
    QTableWidget, QTableWidgetItem, QHeaderView,
    QSlider, QComboBox, QProgressBar, QScrollArea,
    QFrame
)
from PyQt5.QtCore import Qt, QTimer
from PyQt5.QtGui import QPixmap, QFont

from cv.medicine_recognizer import MedicineRecognizer
from database.db_manager import DatabaseManager
from utils.utils import get_image_path

class CVWidget(QWidget):
    """计算机视觉药品识别界面"""
    
    def __init__(self, db_manager: DatabaseManager, parent=None):
        super().__init__(parent)
        self.db_manager = db_manager
        self.current_image_path = None
        self.recognizer = MedicineRecognizer(db_manager)
        self.matches = []
        
        self.init_ui()
    
    def init_ui(self):
        """初始化UI"""
        layout = QVBoxLayout(self)
        layout.setSpacing(15)
        
        # 顶部标题
        title_label = QLabel("药品视觉识别（无标签/模糊标签药品识别）")
        title_font = QFont()
        title_font.setPointSize(16)
        title_font.setBold(True)
        title_label.setFont(title_font)
        layout.addWidget(title_label)
        
        # 检查CV功能状态
        if not self.recognizer.is_available():
            warning_label = QLabel("⚠️ 警告: OpenCV未安装，视觉识别功能不可用\n请运行: pip install opencv-python opencv-contrib-python")
            warning_label.setStyleSheet("color: red; font-weight: bold;")
            layout.addWidget(warning_label)
        
        # 功能说明
        intro_label = QLabel(
            "此功能用于识别无标签或标签模糊的药品。\n"
            "工作原理：通过比较药品的外观特征（颜色、形状、纹理等）与已注册的药品图片进行匹配。\n"
            "使用前请先将已知药品注册到识别库中。"
        )
        intro_label.setStyleSheet("color: #666; padding: 10px;")
        layout.addWidget(intro_label)
        
        # 图片选择区域
        image_group = QGroupBox("选择待识别的药品图片")
        image_layout = QVBoxLayout(image_group)
        
        # 选择图片按钮
        select_layout = QHBoxLayout()
        self.select_btn = QPushButton("选择图片")
        self.select_btn.setMinimumHeight(40)
        self.select_btn.clicked.connect(self.select_image)
        select_layout.addWidget(self.select_btn)
        select_layout.addStretch()
        
        self.camera_btn = QPushButton("📷 摄像头拍照")
        self.camera_btn.setMinimumHeight(40)
        self.camera_btn.clicked.connect(self.capture_from_camera)
        select_layout.addWidget(self.camera_btn)
        
        image_layout.addLayout(select_layout)
        
        # 图片预览
        self.preview_label = QLabel("请选择药品图片")
        self.preview_label.setMinimumSize(400, 300)
        self.preview_label.setAlignment(Qt.AlignCenter)
        self.preview_label.setStyleSheet("""
            QLabel {
                border: 2px dashed #ccc;
                background-color: #f9f9f9;
                border-radius: 10px;
            }
        """)
        image_layout.addWidget(self.preview_label)
        
        layout.addWidget(image_group)
        
        # 识别设置
        settings_group = QGroupBox("识别设置")
        settings_layout = QHBoxLayout(settings_group)
        
        # 相似度阈值
        threshold_label = QLabel("相似度阈值:")
        settings_layout.addWidget(threshold_label)
        
        self.threshold_slider = QSlider(Qt.Horizontal)
        self.threshold_slider.setRange(30, 90)
        self.threshold_slider.setValue(50)
        self.threshold_slider.setTickPosition(QSlider.TicksBelow)
        self.threshold_slider.setTickInterval(10)
        settings_layout.addWidget(self.threshold_slider)
        
        self.threshold_value = QLabel("50%")
        self.threshold_value.setMinimumWidth(50)
        self.threshold_slider.valueChanged.connect(self.update_threshold_label)
        settings_layout.addWidget(self.threshold_value)
        
        settings_layout.addStretch()
        layout.addWidget(settings_group)
        
        # 识别按钮
        recognize_layout = QHBoxLayout()
        recognize_layout.addStretch()
        
        self.recognize_btn = QPushButton("🔍 开始识别")
        self.recognize_btn.setMinimumHeight(50)
        self.recognize_btn.setFont(QFont("", 12, QFont.Bold))
        self.recognize_btn.clicked.connect(self.perform_recognition)
        self.recognize_btn.setEnabled(False)
        recognize_layout.addWidget(self.recognize_btn)
        
        # 注册按钮
        self.register_btn = QPushButton("📥 注册到识别库")
        self.register_btn.setMinimumHeight(50)
        self.register_btn.setFont(QFont("", 12, QFont.Bold))
        self.register_btn.clicked.connect(self.register_to_library)
        self.register_btn.setEnabled(False)
        recognize_layout.addWidget(self.register_btn)
        
        recognize_layout.addStretch()
        layout.addLayout(recognize_layout)
        
        # 进度条
        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        layout.addWidget(self.progress_bar)
        
        # 识别结果区域
        result_group = QGroupBox("识别结果")
        result_layout = QVBoxLayout(result_group)
        
        # 结果表格
        self.result_table = QTableWidget()
        self.result_table.setColumnCount(4)
        self.result_table.setHorizontalHeaderLabels(["药品名称", "相似度", "生产厂家", "有效期"])
        self.result_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.result_table.setSelectionBehavior(QTableWidget.SelectRows)
        self.result_table.setAlternatingRowColors(True)
        self.result_table.setMinimumHeight(200)
        self.result_table.doubleClicked.connect(self.show_medicine_detail)
        
        result_layout.addWidget(self.result_table)
        
        # 结果说明
        self.result_label = QLabel("请选择图片并点击\"开始识别\"")
        self.result_label.setStyleSheet("color: #666; padding: 5px;")
        result_layout.addWidget(self.result_label)
        
        layout.addWidget(result_group)
        layout.addStretch()
    
    def update_threshold_label(self, value):
        """更新阈值显示"""
        self.threshold_value.setText(f"{value}%")
    
    def select_image(self):
        """选择图片文件"""
        file_dialog = QFileDialog()
        file_dialog.setNameFilter("图片文件 (*.png *.jpg *.jpeg *.bmp *.tiff)")
        file_dialog.setViewMode(QFileDialog.List)
        
        if file_dialog.exec_():
            file_paths = file_dialog.selectedFiles()
            if file_paths:
                self.current_image_path = file_paths[0]
                self.display_image(self.current_image_path)
                self.recognize_btn.setEnabled(True)
                self.register_btn.setEnabled(True)
    
    def display_image(self, image_path):
        """显示图片预览"""
        try:
            pixmap = QPixmap(image_path)
            if not pixmap.isNull():
                scaled_pixmap = pixmap.scaled(
                    self.preview_label.size(),
                    Qt.KeepAspectRatio,
                    Qt.SmoothTransformation
                )
                self.preview_label.setPixmap(scaled_pixmap)
                self.preview_label.setText("")
            else:
                self.preview_label.setText("无法加载图片")
        except Exception as e:
            self.preview_label.setText(f"加载图片失败: {str(e)}")
    
    def capture_from_camera(self):
        """从摄像头拍照"""
        try:
            import cv2
            import numpy as np
            from PIL import Image
            
            # 打开摄像头
            cap = cv2.VideoCapture(0)
            
            if not cap.isOpened():
                QMessageBox.warning(self, "错误", "无法打开摄像头")
                return
            
            # 读取一帧
            ret, frame = cap.read()
            cap.release()
            
            if not ret:
                QMessageBox.warning(self, "错误", "无法从摄像头获取图像")
                return
            
            # 保存图片
            from datetime import datetime
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            image_dir = get_image_path()
            self.current_image_path = os.path.join(image_dir, f"cv_capture_{timestamp}.jpg")
            
            # 转换颜色空间
            rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            pil_image = Image.fromarray(rgb_frame)
            pil_image.save(self.current_image_path)
            
            # 显示图片
            self.display_image(self.current_image_path)
            self.recognize_btn.setEnabled(True)
            self.register_btn.setEnabled(True)
            
            QMessageBox.information(self, "成功", f"照片已保存到: {self.current_image_path}")
            
        except ImportError:
            QMessageBox.warning(self, "错误", "需要安装OpenCV才能使用摄像头功能")
        except Exception as e:
            QMessageBox.warning(self, "错误", f"拍照失败: {str(e)}")
    
    def perform_recognition(self):
        """执行识别"""
        if not self.current_image_path:
            QMessageBox.warning(self, "提示", "请先选择图片")
            return
        
        if not self.recognizer.is_available():
            QMessageBox.warning(self, "提示", "OpenCV未安装，无法进行视觉识别")
            return
        
        # 显示进度
        self.progress_bar.setVisible(True)
        self.progress_bar.setRange(0, 0)  # 无限进度
        self.result_label.setText("正在识别中，请稍候...")
        QApplication.processEvents()
        
        try:
            # 获取阈值
            threshold = self.threshold_slider.value() / 100.0
            
            # 执行识别
            self.matches = self.recognizer.recognize_medicine(
                self.current_image_path,
                threshold=threshold
            )
            
            # 显示结果
            self.display_results()
            
        except Exception as e:
            QMessageBox.warning(self, "错误", f"识别失败: {str(e)}")
            self.result_label.setText(f"识别失败: {str(e)}")
        finally:
            self.progress_bar.setVisible(False)
    
    def display_results(self):
        """显示识别结果"""
        # 清空表格
        self.result_table.setRowCount(0)
        
        if not self.matches:
            self.result_label.setText("未找到匹配的药品。可能原因：\n1. 该药品尚未注册到识别库\n2. 图片质量不佳\n3. 相似度阈值设置过高")
            self.result_label.setStyleSheet("color: orange; padding: 5px;")
            return
        
        # 填充表格
        self.result_table.setRowCount(len(self.matches))
        for row, match in enumerate(self.matches):
            medicine_info = match.get('medicine_info', {})
            
            # 药品名称
            name = medicine_info.get('name', '未知') if medicine_info else '未知'
            name_item = QTableWidgetItem(name)
            self.result_table.setItem(row, 0, name_item)
            
            # 相似度
            similarity = match.get('similarity_percent', 0)
            sim_item = QTableWidgetItem(f"{similarity}%")
            # 根据相似度设置颜色
            if similarity >= 80:
                sim_item.setForeground(Qt.darkGreen)
            elif similarity >= 60:
                sim_item.setForeground(Qt.darkYellow)
            else:
                sim_item.setForeground(Qt.gray)
            self.result_table.setItem(row, 1, sim_item)
            
            # 生产厂家
            manufacturer = medicine_info.get('manufacturer', '-') if medicine_info else '-'
            self.result_table.setItem(row, 2, QTableWidgetItem(manufacturer))
            
            # 有效期
            expiry = medicine_info.get('expiry_date', '-') if medicine_info else '-'
            self.result_table.setItem(row, 3, QTableWidgetItem(str(expiry)))
        
        # 更新结果说明
        best_match = self.matches[0]
        best_sim = best_match.get('similarity_percent', 0)
        medicine_info = best_match.get('medicine_info', {})
        best_name = medicine_info.get('name', '未知') if medicine_info else '未知'
        
        if best_sim >= 80:
            confidence = "高度匹配"
            color = "darkGreen"
        elif best_sim >= 60:
            confidence = "中度匹配"
            color = "darkYellow"
        else:
            confidence = "低度匹配（建议人工确认）"
            color = "gray"
        
        self.result_label.setText(
            f"找到 {len(self.matches)} 个匹配结果。\n"
            f"最佳匹配: {best_name} (相似度: {best_sim}%) - {confidence}"
        )
        self.result_label.setStyleSheet(f"color: {color}; padding: 5px; font-weight: bold;")
    
    def show_medicine_detail(self):
        """显示药品详情"""
        current_row = self.result_table.currentRow()
        if current_row < 0 or current_row >= len(self.matches):
            return
        
        match = self.matches[current_row]
        medicine_info = match.get('medicine_info')
        
        if not medicine_info:
            QMessageBox.information(self, "信息", "该匹配项没有详细信息")
            return
        
        # 显示详细信息
        detail_text = f"""
药品名称: {medicine_info.get('name', '-')}
通用名: {medicine_info.get('generic_name', '-')}
生产厂家: {medicine_info.get('manufacturer', '-')}
批号: {medicine_info.get('batch_number', '-')}
有效期: {medicine_info.get('expiry_date', '-')}
规格: {medicine_info.get('specification', '-')}
剂型: {medicine_info.get('dosage_form', '-')}
用法: {medicine_info.get('usage', '-')}
用量: {medicine_info.get('dosage', '-')}
适应症: {medicine_info.get('indications', '-')}
当前数量: {medicine_info.get('current_quantity', 0)}
相似度: {match.get('similarity_percent', 0)}%
        """
        
        msg_box = QMessageBox(self)
        msg_box.setWindowTitle("药品详情")
        msg_box.setText(detail_text)
        msg_box.setIcon(QMessageBox.Information)
        msg_box.exec_()
    
    def register_to_library(self):
        """注册到识别库"""
        if not self.current_image_path:
            QMessageBox.warning(self, "提示", "请先选择图片")
            return
        
        if not self.recognizer.is_available():
            QMessageBox.warning(self, "提示", "OpenCV未安装，无法注册")
            return
        
        # 显示注册对话框
        dialog = RegisterMedicineDialog(self.db_manager, self)
        if dialog.exec_() == QDialog.Accepted:
            medicine_id = dialog.selected_medicine_id
            
            if medicine_id:
                # 注册图片
                success = self.recognizer.register_medicine_image(
                    medicine_id,
                    self.current_image_path
                )
                
                if success:
                    QMessageBox.information(self, "成功", "图片已注册到识别库！\n现在可以识别该药品了。")
                else:
                    QMessageBox.warning(self, "失败", "注册失败")

from PyQt5.QtWidgets import QDialog, QFormLayout, QLineEdit, QComboBox
from PyQt5.QtWidgets import QApplication

class RegisterMedicineDialog(QDialog):
    """注册药品到识别库的对话框"""
    
    def __init__(self, db_manager: DatabaseManager, parent=None):
        super().__init__(parent)
        self.db_manager = db_manager
        self.selected_medicine_id = None
        self.setWindowTitle("注册到识别库")
        self.setMinimumWidth(400)
        self.init_ui()
    
    def init_ui(self):
        """初始化UI"""
        layout = QVBoxLayout(self)
        
        # 说明
        label = QLabel("选择要注册的药品：\n（该图片将与选中的药品关联，用于后续识别）")
        layout.addWidget(label)
        
        # 药品选择
        form_layout = QFormLayout()
        
        self.medicine_combo = QComboBox()
        self.medicine_combo.addItem("请选择药品", None)
        
        # 加载药品列表
        medicines = self.db_manager.get_all_medicines()
        for med in medicines:
            display_text = f"{med['name']} - {med.get('manufacturer', '未知厂家')}"
            self.medicine_combo.addItem(display_text, med['id'])
        
        form_layout.addRow("选择药品:", self.medicine_combo)
        layout.addLayout(form_layout)
        
        # 或者添加新药
        or_label = QLabel("--- 或者添加新药品 ---")
        or_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(or_label)
        
        # 新药品名称
        new_medicine_layout = QFormLayout()
        self.new_medicine_edit = QLineEdit()
        self.new_medicine_edit.setPlaceholderText("输入新药品名称...")
        new_medicine_layout.addRow("新药品名称:", self.new_medicine_edit)
        layout.addLayout(new_medicine_layout)
        
        # 按钮
        button_layout = QHBoxLayout()
        button_layout.addStretch()
        
        ok_btn = QPushButton("确认注册")
        ok_btn.clicked.connect(self.accept_registration)
        button_layout.addWidget(ok_btn)
        
        cancel_btn = QPushButton("取消")
        cancel_btn.clicked.connect(self.reject)
        button_layout.addWidget(cancel_btn)
        
        layout.addLayout(button_layout)
    
    def accept_registration(self):
        """接受注册"""
        # 检查是否选择了现有药品
        medicine_id = self.medicine_combo.currentData()
        new_name = self.new_medicine_edit.text().strip()
        
        if medicine_id:
            # 使用现有药品
            self.selected_medicine_id = medicine_id
            self.accept()
        elif new_name:
            # 创建新药品
            medicine_data = {
                'name': new_name,
                'current_quantity': 0
            }
            result = self.db_manager.add_medicine(medicine_data)
            if result > 0:
                self.selected_medicine_id = result
                self.accept()
            else:
                QMessageBox.warning(self, "错误", "创建药品失败")
        else:
            QMessageBox.warning(self, "提示", "请选择现有药品或输入新药品名称")
