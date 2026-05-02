import sys
import os
from PyQt5.QtWidgets import QApplication
from PyQt5.QtCore import Qt

# 添加项目根目录到Python路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from gui.main_window import MainWindow
from database.db_manager import DatabaseManager
from utils.config import Config
from services.service_factory import init_service_factory

def main():
    """主程序入口"""
    # 初始化配置
    config = Config()
    
    # 初始化数据库
    db_manager = DatabaseManager()
    db_manager.init_database()
    
    # 初始化服务工厂
    init_service_factory(db_manager)
    
    # 创建应用
    app = QApplication(sys.argv)
    app.setApplicationName("智能药箱管家")
    app.setApplicationVersion("1.0.0")
    
    # 设置全局样式
    app.setStyle('Fusion')
    
    # 创建主窗口
    window = MainWindow(db_manager, config)
    window.show()
    
    # 运行应用
    sys.exit(app.exec_())

if __name__ == "__main__":
    main()
