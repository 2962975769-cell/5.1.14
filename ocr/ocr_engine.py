import os
import re
from typing import Optional, Dict, Any
from pathlib import Path
from PIL import Image
import pytesseract

class OCREngine:
    """OCR引擎类，用于识别药品包装文字"""
    
    def __init__(self, tesseract_path: Optional[str] = None):
        """初始化OCR引擎"""
        if tesseract_path and os.path.exists(tesseract_path):
            pytesseract.pytesseract.tesseract_cmd = tesseract_path
        
        # 检查Tesseract是否可用
        self.is_available = self._check_tesseract_available()
    
    def _check_tesseract_available(self) -> bool:
        """检查Tesseract是否可用"""
        try:
            version = pytesseract.get_tesseract_version()
            return True
        except Exception as e:
            print(f"Tesseract未安装或不可用: {e}")
            return False
    
    def recognize_text(self, image_path: str, lang: str = 'chi_sim+eng') -> str:
        """从图片中识别文字
        
        Args:
            image_path: 图片路径
            lang: 语言，默认中文+英文
        
        Returns:
            识别出的文字内容
        """
        if not self.is_available:
            return ""
        
        try:
            # 打开图片并预处理
            img = Image.open(image_path)
            
            # 灰度化
            img = img.convert('L')
            
            # 二值化（可选，根据图片质量调整）
            # threshold = 128
            # img = img.point(lambda p: p > threshold and 255)
            
            # 识别文字
            text = pytesseract.image_to_string(img, lang=lang)
            
            return text
        except Exception as e:
            print(f"OCR识别失败: {e}")
            return ""
    
    def recognize_from_pil(self, image: Image.Image, lang: str = 'chi_sim+eng') -> str:
        """从PIL图片对象识别文字"""
        if not self.is_available:
            return ""
        
        try:
            text = pytesseract.image_to_string(image, lang=lang)
            return text
        except Exception as e:
            print(f"OCR识别失败: {e}")
            return ""

class MedicineInfoParser:
    """药品信息解析器，从OCR文本中提取药品信息"""
    
    def __init__(self):
        """初始化解析器"""
        # 常见药品关键字
        self.medicine_keywords = [
            '片', '胶囊', '颗粒', '口服液', '注射液', '注射剂',
            '软膏', '乳膏', '凝胶', '栓剂', '气雾剂', '喷雾剂',
            '分散片', '缓释片', '控释片', '肠溶片', '糖衣片',
            '丸', '散', '膏', '丹', '口服液', '合剂', '糖浆',
            '阿莫西林', '头孢', '阿奇', '左氧', '布洛芬',
            '对乙酰氨基酚', '二甲双胍', '格列', '氨氯地平',
            '硝苯地平', '缬沙坦', '氯沙坦', '阿托伐他汀',
            '瑞舒伐他汀', '阿司匹林', '氯吡格雷', '奥美拉唑',
            '泮托拉唑', '雷贝拉唑', '兰索拉唑', '埃索美拉唑'
        ]
    
    def parse(self, text: str) -> Dict[str, Any]:
        """解析药品信息
        
        Args:
            text: OCR识别出的文本
        
        Returns:
            包含药品信息的字典
        """
        result = {
            'name': None,
            'generic_name': None,
            'manufacturer': None,
            'batch_number': None,
            'expiry_date': None,
            'specification': None,
            'usage': None,
            'dosage': None,
            'indications': None,
            'raw_text': text
        }
        
        # 按行处理
        lines = [line.strip() for line in text.split('\n') if line.strip()]
        
        # 提取药品名称（通常在第一行或最显眼的位置）
        result['name'] = self._extract_medicine_name(lines)
        
        # 提取有效期
        result['expiry_date'] = self._extract_expiry_date(text)
        
        # 提取批号
        result['batch_number'] = self._extract_batch_number(text)
        
        # 提取生产厂家
        result['manufacturer'] = self._extract_manufacturer(lines)
        
        # 提取规格
        result['specification'] = self._extract_specification(text)
        
        # 提取用法用量
        usage_dosage = self._extract_usage_dosage(text)
        result['usage'] = usage_dosage.get('usage')
        result['dosage'] = usage_dosage.get('dosage')
        
        # 提取适应症
        result['indications'] = self._extract_indications(text)
        
        return result
    
    def _extract_medicine_name(self, lines: list) -> Optional[str]:
        """提取药品名称"""
        # 首先尝试找包含药品关键字的行
        for line in lines:
            for keyword in self.medicine_keywords:
                if keyword in line and len(line) > 2:
                    # 清理行，移除空格和特殊字符
                    clean_line = re.sub(r'[\s\(\)\[\]\{\}]+', '', line)
                    if len(clean_line) > 2:
                        return clean_line
        
        # 如果没找到，返回第一行（通常是药名）
        if lines:
            # 清理第一行
            first_line = re.sub(r'[\s\(\)\[\]\{\}]+', '', lines[0])
            if len(first_line) > 2:
                return first_line
        
        return None
    
    def _extract_expiry_date(self, text: str) -> Optional[str]:
        """提取有效期"""
        # 匹配日期模式
        date_patterns = [
            r'有效期至?[\s:：]*(\d{4}[\-/年\.]\d{1,2}[\-/月\.]?\d{0,2})',
            r'EXP[\s:：]*(\d{4}[\-/\.]\d{1,2}[\-/\.]*\d{0,2})',
            r'有效期[\s:：]*(\d{4}[\-/年\.]\d{1,2}[\-/月\.]?\d{0,2})',
            r'失效期[\s:：]*(\d{4}[\-/年\.]\d{1,2}[\-/月\.]?\d{0,2})',
            r'\b(\d{4}[\-/年\.]\d{1,2}[\-/月\.]\d{1,2})\b',
        ]
        
        for pattern in date_patterns:
            match = re.search(pattern, text)
            if match:
                date_str = match.group(1)
                # 规范化日期格式
                date_str = re.sub(r'[年\.]', '-', date_str)
                date_str = re.sub(r'[月日/]', '', date_str)
                # 确保是YYYY-MM格式或YYYY-MM-DD
                if re.match(r'\d{4}-\d{2}(-\d{2})?', date_str):
                    return date_str
        
        return None
    
    def _extract_batch_number(self, text: str) -> Optional[str]:
        """提取批号"""
        batch_patterns = [
            r'批号[\s:：]*([A-Za-z0-9\-_]+)',
            r'生产批号[\s:：]*([A-Za-z0-9\-_]+)',
            r'Batch[\s:：No.]*([A-Za-z0-9\-_]+)',
            r'Lot[\s:：No.]*([A-Za-z0-9\-_]+)',
        ]
        
        for pattern in batch_patterns:
            match = re.search(pattern, text)
            if match:
                return match.group(1)
        
        return None
    
    def _extract_manufacturer(self, lines: list) -> Optional[str]:
        """提取生产厂家"""
        manufacturer_keywords = [
            '制药', '药业', '医药', '生物', '科技',
            '制药厂', '药业公司', '医药公司', '生物制药'
        ]
        
        for line in lines:
            for keyword in manufacturer_keywords:
                if keyword in line:
                    # 清理行
                    clean_line = line.strip()
                    # 移除常见前缀
                    clean_line = re.sub(r'^生产企业[:：]?', '', clean_line)
                    clean_line = re.sub(r'^厂家[:：]?', '', clean_line)
                    clean_line = re.sub(r'^企业[:：]?', '', clean_line)
                    return clean_line.strip()
        
        return None
    
    def _extract_specification(self, text: str) -> Optional[str]:
        """提取规格"""
        spec_patterns = [
            r'规格[\s:：]*([^\n。，；]+)',
            r'每片[\s:：]*([^\n。，；]+)',
            r'每粒[\s:：]*([^\n。，；]+)',
            r'每袋[\s:：]*([^\n。，；]+)',
            r'(\d+\.?\d*\s*[mgmgMLmlμgμg]+)',
        ]
        
        for pattern in spec_patterns:
            match = re.search(pattern, text)
            if match:
                spec = match.group(1).strip()
                if len(spec) > 1:
                    return spec
        
        return None
    
    def _extract_usage_dosage(self, text: str) -> Dict[str, Optional[str]]:
        """提取用法用量"""
        result = {'usage': None, 'dosage': None}
        
        # 用法用量关键字
        usage_keywords = ['用法用量', '用法与用量', '用量用法']
        dosage_patterns = [
            r'口服[，,\s]*每次?(\d+)[片粒颗袋]',
            r'每次?(\d+)[片粒颗袋]',
            r'每日?(\d+)[次]',
            r'一日?(\d+)[次]',
        ]
        
        # 查找用法用量段落
        for keyword in usage_keywords:
            idx = text.find(keyword)
            if idx != -1:
                # 提取关键字后的内容
                usage_text = text[idx + len(keyword):]
                # 截取到下一个大标题或段落结束
                next_keywords = ['适应症', '禁忌', '注意事项', '不良反应', '药理作用', '规格', '贮藏', '包装', '有效期']
                end_idx = len(usage_text)
                for nk in next_keywords:
                    ni = usage_text.find(nk)
                    if ni != -1 and ni < end_idx:
                        end_idx = ni
                
                usage_dosage_text = usage_text[:end_idx].strip()
                
                # 提取用法
                if '口服' in usage_dosage_text:
                    result['usage'] = '口服'
                elif '外用' in usage_dosage_text:
                    result['usage'] = '外用'
                elif '静脉' in usage_dosage_text or '注射' in usage_dosage_text:
                    result['usage'] = '注射'
                
                # 提取具体用量
                result['dosage'] = usage_dosage_text
                break
        
        return result
    
    def _extract_indications(self, text: str) -> Optional[str]:
        """提取适应症"""
        indication_keywords = ['适应症', '功能主治', '适用于']
        
        for keyword in indication_keywords:
            idx = text.find(keyword)
            if idx != -1:
                # 提取关键字后的内容
                indication_text = text[idx + len(keyword):]
                # 截取到下一个大标题
                next_keywords = ['用法用量', '禁忌', '注意事项', '不良反应', '药理作用', '规格', '贮藏', '包装', '有效期']
                end_idx = len(indication_text)
                for nk in next_keywords:
                    ni = indication_text.find(nk)
                    if ni != -1 and ni < end_idx:
                        end_idx = ni
                
                result = indication_text[:end_idx].strip()
                # 清理开头的冒号等
                result = re.sub(r'^[:：\s]+', '', result)
                return result if result else None
        
        return None
