import os
import json
from pathlib import Path

class Config:
    """配置管理类"""
    
    def __init__(self, config_file=None):
        """初始化配置"""
        if config_file is None:
            # 默认配置文件路径
            config_dir = Path.home() / ".smart_medicine_box"
            config_dir.mkdir(exist_ok=True)
            self.config_file = config_dir / "config.json"
        else:
            self.config_file = Path(config_file)
        
        # 数据库文件路径
        self.db_path = config_dir / "medicine_box.db"
        
        # 默认配置
        self.default_config = {
            "theme": "light",
            "language": "zh_CN",
            "ocr_engine": "tesseract",
            "tesseract_path": "",
            "reminder_sound": True,
            "reminder_popup": True,
            "auto_check_medicine": True,
            "check_interval": 24,  # 小时
            "last_check_date": ""
        }
        
        # 加载配置
        self.config = self.load_config()
    
    def load_config(self):
        """加载配置文件"""
        if self.config_file.exists():
            try:
                with open(self.config_file, 'r', encoding='utf-8') as f:
                    config = json.load(f)
                    # 合并默认配置
                    return {**self.default_config, **config}
            except Exception as e:
                print(f"加载配置文件失败: {e}")
                return self.default_config.copy()
        else:
            # 创建默认配置
            self.save_config(self.default_config)
            return self.default_config.copy()
    
    def save_config(self, config=None):
        """保存配置文件"""
        if config is None:
            config = self.config
        
        try:
            with open(self.config_file, 'w', encoding='utf-8') as f:
                json.dump(config, f, ensure_ascii=False, indent=2)
            return True
        except Exception as e:
            print(f"保存配置文件失败: {e}")
            return False
    
    def get(self, key, default=None):
        """获取配置项"""
        return self.config.get(key, default)
    
    def set(self, key, value):
        """设置配置项"""
        self.config[key] = value
        self.save_config()
    
    def get_db_path(self):
        """获取数据库路径"""
        return str(self.db_path)
