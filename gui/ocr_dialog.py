import os
from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QFileDialog, QTextEdit, QGroupBox,
    QFormLayout, QLineEdit, QDateEdit, QSpinBox,
    QComboBox, QMessageBox, QScrollArea, QFrame
)
from PyQt5.QtCore import Qt, QDate
from PyQt5.QtGui import QPixmap, QFont
from PIL import Image

from ocr.ocr_engine import OCREngine, MedicineInfoParser
from database.db_manager import DatabaseManager
from utils.utils import get_image_path

class OCRWidget(QWidget):
    """OCR识别界面"""
    
    def __init__(self, db_manager: DatabaseManager, parent=None):
        super().__init__(parent)
        self.db_manager = db_manager
        self.current_image_path = None
        self.ocr_engine = OCREngine()
        self.parser = MedicineInfoParser()
        self.parsed_info = None
        
        self.init_ui()
    
    def init_ui(self):
        """初始化UI"""
        layout = QVBoxLayout(self)
        layout.setSpacing(15)
        
        # 顶部说明
        title_label = QLabel("药品包装OCR识别")
        title_font = QFont()
        title_font.setPointSize(16)
        title_font.setBold(True)
        title_label.setFont(title_font)
        layout.addWidget(title_label)
        
        # 检查OCR引擎状态
        if not self.ocr_engine.is_available:
            warning_label = QLabel("⚠️ 警告: Tesseract OCR引擎未安装，部分功能可能不可用")
            warning_label.setStyleSheet("color: red; font-weight: bold;")
            layout.addWidget(warning_label)
        
        # 图片选择区域
        image_group = QGroupBox("选择药品包装图片")
        image_layout = QVBoxLayout(image_group)
        
        # 选择图片按钮
        select_layout = QHBoxLayout()
        self.select_btn = QPushButton("选择图片")
        self.select_btn.setMinimumHeight(40)
        self.select_btn.clicked.connect(self.select_image)
        select_layout.addWidget(self.select_btn)
        select_layout.addStretch()
        
        # 摄像头按钮（可选）
        self.camera_btn = QPushButton("📷 摄像头拍照")
        self.camera_btn.setMinimumHeight(40)
        self.camera_btn.clicked.connect(self.capture_from_camera)
        select_layout.addWidget(self.camera_btn)
        
        image_layout.addLayout(select_layout)
        
        # 图片预览
        self.preview_label = QLabel("请选择药品包装图片")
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
        
        # 识别按钮
        self.recognize_btn = QPushButton("🔍 开始OCR识别")
        self.recognize_btn.setMinimumHeight(50)
        self.recognize_btn.setFont(QFont("", 12, QFont.Bold))
        self.recognize_btn.clicked.connect(self.perform_ocr)
        self.recognize_btn.setEnabled(False)
        layout.addWidget(self.recognize_btn)
        
        # 识别结果区域
        result_group = QGroupBox("识别结果")
        result_layout = QVBoxLayout(result_group)
        
        # 原始文本
        raw_text_label = QLabel("原始识别文本:")
        result_layout.addWidget(raw_text_label)
        
        self.raw_text_edit = QTextEdit()
        self.raw_text_edit.setReadOnly(True)
        self.raw_text_edit.setMaximumHeight(100)
        result_layout.addWidget(self.raw_text_edit)
        
        # 解析后的信息
        parsed_label = QLabel("解析出的药品信息:")
        result_layout.addWidget(parsed_label)
        
        # 创建表单显示解析结果
        form_layout = QFormLayout()
        
        self.name_edit = QLineEdit()
        form_layout.addRow("药品名称:", self.name_edit)
        
        self.generic_name_edit = QLineEdit()
        form_layout.addRow("通用名:", self.generic_name_edit)
        
        self.manufacturer_edit = QLineEdit()
        form_layout.addRow("生产厂家:", self.manufacturer_edit)
        
        self.batch_number_edit = QLineEdit()
        form_layout.addRow("批号:", self.batch_number_edit)
        
        self.expiry_date_edit = QDateEdit()
        self.expiry_date_edit.setCalendarPopup(True)
        self.expiry_date_edit.setDate(QDate.currentDate().addYears(1))
        form_layout.addRow("有效期:", self.expiry_date_edit)
        
        self.specification_edit = QLineEdit()
        form_layout.addRow("规格:", self.specification_edit)
        
        self.usage_edit = QLineEdit()
        form_layout.addRow("用法:", self.usage_edit)
        
        self.dosage_edit = QLineEdit()
        form_layout.addRow("用量:", self.dosage_edit)
        
        self.current_quantity_spin = QSpinBox()
        self.current_quantity_spin.setRange(0, 10000)
        form_layout.addRow("当前数量:", self.current_quantity_spin)
        
        result_layout.addLayout(form_layout)
        
        layout.addWidget(result_group)
        
        # 保存按钮
        save_layout = QHBoxLayout()
        save_layout.addStretch()
        
        self.save_btn = QPushButton("💾 保存到药品库")
        self.save_btn.setMinimumHeight(45)
        self.save_btn.setFont(QFont("", 11, QFont.Bold))
        self.save_btn.clicked.connect(self.save_to_database)
        self.save_btn.setEnabled(False)
        save_layout.addWidget(self.save_btn)
        
        layout.addLayout(save_layout)
        layout.addStretch()
    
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
    
    def display_image(self, image_path):
        """显示图片预览"""
        try:
            pixmap = QPixmap(image_path)
            if not pixmap.isNull():
                # 缩放图片以适应标签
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
            from io import BytesIO
            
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
            self.current_image_path = os.path.join(image_dir, f"capture_{timestamp}.jpg")
            
            # 转换颜色空间（OpenCV使用BGR，PIL使用RGB）
            rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            pil_image = Image.fromarray(rgb_frame)
            pil_image.save(self.current_image_path)
            
            # 显示图片
            self.display_image(self.current_image_path)
            self.recognize_btn.setEnabled(True)
            
            QMessageBox.information(self, "成功", f"照片已保存到: {self.current_image_path}")
            
        except ImportError:
            QMessageBox.warning(self, "错误", "需要安装OpenCV才能使用摄像头功能\n请运行: pip install opencv-python")
        except Exception as e:
            QMessageBox.warning(self, "错误", f"拍照失败: {str(e)}")
    
    def perform_ocr(self):
        """执行OCR识别"""
        if not self.current_image_path:
            QMessageBox.warning(self, "提示", "请先选择图片")
            return
        
        if not self.ocr_engine.is_available:
            QMessageBox.warning(self, "提示", "OCR引擎不可用，请先安装Tesseract")
            return
        
        # 显示识别中状态
        self.raw_text_edit.setPlainText("正在识别中...")
        QApplication.processEvents()
        
        try:
            # 执行OCR
            text = self.ocr_engine.recognize_text(self.current_image_path)
            
            if not text.strip():
                QMessageBox.information(self, "提示", "未能识别出文字，请尝试更清晰的图片")
                self.raw_text_edit.setPlainText("")
                return
            
            # 显示原始文本
            self.raw_text_edit.setPlainText(text)
            
            # 解析药品信息
            self.parsed_info = self.parser.parse(text)
            
            # 填充表单
            self.fill_form_with_parsed_info()
            
            # 启用保存按钮
            self.save_btn.setEnabled(True)
            
            QMessageBox.information(self, "完成", "OCR识别完成！请检查并修正识别结果后保存。")
            
        except Exception as e:
            QMessageBox.warning(self, "错误", f"OCR识别失败: {str(e)}")
            self.raw_text_edit.setPlainText(f"识别失败: {str(e)}")
    
    def fill_form_with_parsed_info(self):
        """用解析出的信息填充表单"""
        if not self.parsed_info:
            return
        
        # 药品名称
        if self.parsed_info.get('name'):
            self.name_edit.setText(self.parsed_info['name'])
        
        # 通用名
        if self.parsed_info.get('generic_name'):
            self.generic_name_edit.setText(self.parsed_info['generic_name'])
        
        # 生产厂家
        if self.parsed_info.get('manufacturer'):
            self.manufacturer_edit.setText(self.parsed_info['manufacturer'])
        
        # 批号
        if self.parsed_info.get('batch_number'):
            self.batch_number_edit.setText(self.parsed_info['batch_number'])
        
        # 有效期
        expiry_date = self.parsed_info.get('expiry_date')
        if expiry_date:
            try:
                # 尝试解析日期
                import re
                # 处理YYYY-MM或YYYY-MM-DD格式
                date_match = re.match(r'(\d{4})-(\d{1,2})(-(\d{1,2}))?', expiry_date)
                if date_match:
                    year = int(date_match.group(1))
                    month = int(date_match.group(2))
                    day = int(date_match.group(4)) if date_match.group(4) else 1
                    qdate = QDate(year, month, day)
                    if qdate.isValid():
                        self.expiry_date_edit.setDate(qdate)
            except:
                pass
        
        # 规格
        if self.parsed_info.get('specification'):
            self.specification_edit.setText(self.parsed_info['specification'])
        
        # 用法
        if self.parsed_info.get('usage'):
            self.usage_edit.setText(self.parsed_info['usage'])
        
        # 用量
        if self.parsed_info.get('dosage'):
            self.dosage_edit.setText(self.parsed_info['dosage'])
    
    def save_to_database(self):
        """保存到数据库"""
        name = self.name_edit.text().strip()
        if not name:
            QMessageBox.warning(self, "提示", "请输入药品名称")
            return
        
        # 准备数据
        medicine_data = {
            'name': name,
            'generic_name': self.generic_name_edit.text().strip(),
            'manufacturer': self.manufacturer_edit.text().strip(),
            'batch_number': self.batch_number_edit.text().strip(),
            'expiry_date': self.expiry_date_edit.date().toString(Qt.ISODate),
            'specification': self.specification_edit.text().strip(),
            'usage': self.usage_edit.text().strip(),
            'dosage': self.dosage_edit.text().strip(),
            'current_quantity': self.current_quantity_spin.value(),
            'minimum_quantity': 0,
            'image_path': self.current_image_path
        }
        
        # 保存到数据库
        result = self.db_manager.add_medicine(medicine_data)
        
        if result > 0:
            QMessageBox.information(self, "成功", f"药品已保存到药品库！\n药品ID: {result}")
            # 清空表单
            self.clear_form()
            self.save_btn.setEnabled(False)
        else:
            QMessageBox.warning(self, "失败", "保存药品信息失败")
    
    def clear_form(self):
        """清空表单"""
        self.name_edit.clear()
        self.generic_name_edit.clear()
        self.manufacturer_edit.clear()
        self.batch_number_edit.clear()
        self.expiry_date_edit.setDate(QDate.currentDate().addYears(1))
        self.specification_edit.clear()
        self.usage_edit.clear()
        self.dosage_edit.clear()
        self.current_quantity_spin.setValue(0)
        self.raw_text_edit.clear()
        self.preview_label.setText("请选择药品包装图片")
        self.preview_label.setPixmap(QPixmap())
        self.current_image_path = None
        self.parsed_info = None
        self.recognize_btn.setEnabled(False)

# 需要导入QApplication
from PyQt5.QtWidgets import QApplication
