import os
import re
from datetime import datetime, date
from pathlib import Path

def get_application_path():
    """获取应用程序路径"""
    if hasattr(sys, 'frozen'):
        # 打包后的路径
        return os.path.dirname(sys.executable)
    else:
        # 开发环境路径
        return os.path.dirname(os.path.abspath(__file__))

def get_data_path():
    """获取数据存储路径"""
    data_dir = Path.home() / ".smart_medicine_box" / "data"
    data_dir.mkdir(parents=True, exist_ok=True)
    return str(data_dir)

def get_image_path():
    """获取图片存储路径"""
    image_dir = Path.home() / ".smart_medicine_box" / "images"
    image_dir.mkdir(parents=True, exist_ok=True)
    return str(image_dir)

def parse_date(date_string):
    """解析日期字符串，支持多种格式"""
    formats = [
        "%Y-%m-%d",
        "%Y/%m/%d",
        "%Y.%m.%d",
        "%Y年%m月%d日",
        "%y-%m-%d",
        "%y/%m/%d",
        "%y.%m.%d",
    ]
    
    for fmt in formats:
        try:
            return datetime.strptime(date_string.strip(), fmt).date()
        except ValueError:
            continue
    
    return None

def format_date(date_obj, format_str="%Y年%m月%d日"):
    """格式化日期对象为字符串"""
    if isinstance(date_obj, date):
        return date_obj.strftime(format_str)
    elif isinstance(date_obj, str):
        # 尝试解析字符串日期
        parsed = parse_date(date_obj)
        if parsed:
            return parsed.strftime(format_str)
    return date_obj

def extract_dosage(text):
    """从文本中提取用法用量信息"""
    # 常见的用量模式
    patterns = [
        r'口服[，,\s]*每次?(\d+)[片粒颗袋]',
        r'每次?(\d+)[片粒颗袋]',
        r'每日?(\d+)[次]',
        r'一日?(\d+)[次]',
        r'(\d+)[片粒颗袋]\/次',
        r'(\d+)[次]\/日',
        r'饭后服用',
        r'饭前服用',
        r'空腹服用',
        r'睡前服用',
    ]
    
    dosage_info = {
        'dosage_per_time': None,
        'times_per_day': None,
        'time_advice': None  # 时间建议（饭前、饭后等）
    }
    
    for line in text.split('\n'):
        line = line.strip()
        if not line:
            continue
        
        # 检查用量
        match = re.search(r'每次?(\d+)[片粒颗袋]', line)
        if match and not dosage_info['dosage_per_time']:
            dosage_info['dosage_per_time'] = int(match.group(1))
        
        match = re.search(r'(\d+)[片粒颗袋]\/次', line)
        if match and not dosage_info['dosage_per_time']:
            dosage_info['dosage_per_time'] = int(match.group(1))
        
        # 检查次数
        match = re.search(r'每日?(\d+)[次]', line)
        if match and not dosage_info['times_per_day']:
            dosage_info['times_per_day'] = int(match.group(1))
        
        match = re.search(r'一日?(\d+)[次]', line)
        if match and not dosage_info['times_per_day']:
            dosage_info['times_per_day'] = int(match.group(1))
        
        match = re.search(r'(\d+)[次]\/日', line)
        if match and not dosage_info['times_per_day']:
            dosage_info['times_per_day'] = int(match.group(1))
        
        # 检查时间建议
        if '饭后' in line:
            dosage_info['time_advice'] = '饭后'
        elif '饭前' in line:
            dosage_info['time_advice'] = '饭前'
        elif '空腹' in line:
            dosage_info['time_advice'] = '空腹'
        elif '睡前' in line:
            dosage_info['time_advice'] = '睡前'
    
    return dosage_info

def validate_email(email):
    """验证邮箱格式"""
    pattern = r'^[\w\.-]+@[\w\.-]+\.\w+$'
    return re.match(pattern, email) is not None

def validate_phone(phone):
    """验证手机号格式（支持中国手机号）"""
    pattern = r'^1[3-9]\d{9}$'
    return re.match(pattern, phone) is not None

def get_days_until_expiry(expiry_date):
    """计算距离过期的天数"""
    if isinstance(expiry_date, str):
        expiry_date = parse_date(expiry_date)
    
    if expiry_date is None:
        return None
    
    today = date.today()
    delta = expiry_date - today
    return delta.days

import sys
