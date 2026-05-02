import sqlite3
import os
from datetime import datetime, date
from typing import List, Dict, Optional, Any
from pathlib import Path
import json

class DatabaseManager:
    """数据库管理类"""
    
    def __init__(self, db_path=None):
        """初始化数据库连接"""
        if db_path is None:
            # 默认数据库路径
            db_dir = Path.home() / ".smart_medicine_box"
            db_dir.mkdir(exist_ok=True)
            self.db_path = str(db_dir / "medicine_box.db")
        else:
            self.db_path = db_path
        
        self.connection = None
        self.cursor = None
    
    def connect(self):
        """连接到数据库"""
        try:
            self.connection = sqlite3.connect(self.db_path)
            self.connection.row_factory = sqlite3.Row  # 允许使用列名访问
            self.cursor = self.connection.cursor()
            return True
        except sqlite3.Error as e:
            print(f"数据库连接失败: {e}")
            return False
    
    def disconnect(self):
        """断开数据库连接"""
        if self.connection:
            self.connection.commit()
            self.connection.close()
            self.connection = None
            self.cursor = None
    
    def init_database(self):
        """初始化数据库，创建表结构"""
        if not self.connect():
            return False
        
        try:
            # 创建家庭成员表
            self.cursor.execute('''
                CREATE TABLE IF NOT EXISTS family_members (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    age INTEGER,
                    gender TEXT,
                    phone TEXT,
                    email TEXT,
                    notes TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            # 创建药品信息表
            self.cursor.execute('''
                CREATE TABLE IF NOT EXISTS medicines (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    generic_name TEXT,
                    manufacturer TEXT,
                    batch_number TEXT,
                    expiry_date DATE,
                    dosage_form TEXT,
                    specification TEXT,
                    usage TEXT,
                    dosage TEXT,
                    indications TEXT,
                    contraindications TEXT,
                    precautions TEXT,
                    storage_condition TEXT,
                    current_quantity INTEGER DEFAULT 0,
                    minimum_quantity INTEGER DEFAULT 0,
                    image_path TEXT,
                    barcode TEXT,
                    notes TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            # 创建用药计划表
            self.cursor.execute('''
                CREATE TABLE IF NOT EXISTS medication_plans (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    member_id INTEGER NOT NULL,
                    medicine_id INTEGER NOT NULL,
                    dosage_per_time INTEGER,
                    dosage_unit TEXT DEFAULT '片',
                    times_per_day INTEGER,
                    time_advice TEXT,
                    start_date DATE,
                    end_date DATE,
                    is_active BOOLEAN DEFAULT 1,
                    remind_me BOOLEAN DEFAULT 1,
                    notes TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (member_id) REFERENCES family_members (id),
                    FOREIGN KEY (medicine_id) REFERENCES medicines (id)
                )
            ''')
            
            # 创建用药记录表
            self.cursor.execute('''
                CREATE TABLE IF NOT EXISTS medication_records (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    member_id INTEGER NOT NULL,
                    medicine_id INTEGER NOT NULL,
                    plan_id INTEGER,
                    dosage_taken INTEGER,
                    dosage_unit TEXT DEFAULT '片',
                    taken_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    is_skipped BOOLEAN DEFAULT 0,
                    is_late BOOLEAN DEFAULT 0,
                    notes TEXT,
                    FOREIGN KEY (member_id) REFERENCES family_members (id),
                    FOREIGN KEY (medicine_id) REFERENCES medicines (id),
                    FOREIGN KEY (plan_id) REFERENCES medication_plans (id)
                )
            ''')
            
            # 创建提醒配置表
            self.cursor.execute('''
                CREATE TABLE IF NOT EXISTS reminders (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    plan_id INTEGER NOT NULL,
                    remind_time TEXT NOT NULL,
                    is_enabled BOOLEAN DEFAULT 1,
                    last_reminded_at TIMESTAMP,
                    sound_enabled BOOLEAN DEFAULT 1,
                    popup_enabled BOOLEAN DEFAULT 1,
                    FOREIGN KEY (plan_id) REFERENCES medication_plans (id)
                )
            ''')
            
            # 创建药品图片表（用于CV识别）
            self.cursor.execute('''
                CREATE TABLE IF NOT EXISTS medicine_images (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    medicine_id INTEGER,
                    image_path TEXT NOT NULL,
                    image_hash TEXT,
                    features TEXT,  # JSON存储的特征数据
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (medicine_id) REFERENCES medicines (id)
                )
            ''')
            
            # 创建系统配置表
            self.cursor.execute('''
                CREATE TABLE IF NOT EXISTS system_settings (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    setting_key TEXT UNIQUE NOT NULL,
                    setting_value TEXT,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            # 创建索引以提高查询性能
            self.cursor.execute('CREATE INDEX IF NOT EXISTS idx_medicines_expiry ON medicines(expiry_date)')
            self.cursor.execute('CREATE INDEX IF NOT EXISTS idx_records_taken_at ON medication_records(taken_at)')
            self.cursor.execute('CREATE INDEX IF NOT EXISTS idx_plans_active ON medication_plans(is_active)')
            self.cursor.execute('CREATE INDEX IF NOT EXISTS idx_reminders_enabled ON reminders(is_enabled)')
            
            self.connection.commit()
            return True
            
        except sqlite3.Error as e:
            print(f"数据库初始化失败: {e}")
            return False
        finally:
            self.disconnect()
    
    # ==================== 家庭成员操作 ====================
    
    def add_member(self, member_data: Dict) -> int:
        """添加新家庭成员"""
        if not self.connect():
            return -1
        
        try:
            self.cursor.execute('''
                INSERT INTO family_members (name, age, gender, phone, email, notes)
                VALUES (?, ?, ?, ?, ?, ?)
            ''', (
                member_data.get('name'),
                member_data.get('age'),
                member_data.get('gender'),
                member_data.get('phone'),
                member_data.get('email'),
                member_data.get('notes')
            ))
            self.connection.commit()
            return self.cursor.lastrowid
        except sqlite3.Error as e:
            print(f"添加家庭成员失败: {e}")
            return -1
        finally:
            self.disconnect()
    
    def get_all_members(self) -> List[Dict]:
        """获取所有家庭成员"""
        if not self.connect():
            return []
        
        try:
            self.cursor.execute('SELECT * FROM family_members ORDER BY name')
            rows = self.cursor.fetchall()
            return [dict(row) for row in rows]
        except sqlite3.Error as e:
            print(f"获取家庭成员列表失败: {e}")
            return []
        finally:
            self.disconnect()
    
    def get_member(self, member_id: int) -> Optional[Dict]:
        """获取单个家庭成员信息"""
        if not self.connect():
            return None
        
        try:
            self.cursor.execute('SELECT * FROM family_members WHERE id = ?', (member_id,))
            row = self.cursor.fetchone()
            return dict(row) if row else None
        except sqlite3.Error as e:
            print(f"获取家庭成员信息失败: {e}")
            return None
        finally:
            self.disconnect()
    
    def update_member(self, member_id: int, member_data: Dict) -> bool:
        """更新家庭成员信息"""
        if not self.connect():
            return False
        
        try:
            self.cursor.execute('''
                UPDATE family_members 
                SET name=?, age=?, gender=?, phone=?, email=?, notes=?, updated_at=CURRENT_TIMESTAMP
                WHERE id=?
            ''', (
                member_data.get('name'),
                member_data.get('age'),
                member_data.get('gender'),
                member_data.get('phone'),
                member_data.get('email'),
                member_data.get('notes'),
                member_id
            ))
            self.connection.commit()
            return self.cursor.rowcount > 0
        except sqlite3.Error as e:
            print(f"更新家庭成员失败: {e}")
            return False
        finally:
            self.disconnect()
    
    def delete_member(self, member_id: int) -> bool:
        """删除家庭成员"""
        if not self.connect():
            return False
        
        try:
            # 先检查是否有关联的用药计划
            self.cursor.execute('SELECT COUNT(*) FROM medication_plans WHERE member_id = ?', (member_id,))
            count = self.cursor.fetchone()[0]
            if count > 0:
                print(f"无法删除成员：存在 {count} 个关联的用药计划")
                return False
            
            self.cursor.execute('DELETE FROM family_members WHERE id = ?', (member_id,))
            self.connection.commit()
            return self.cursor.rowcount > 0
        except sqlite3.Error as e:
            print(f"删除家庭成员失败: {e}")
            return False
        finally:
            self.disconnect()
    
    # ==================== 药品信息操作 ====================
    
    def add_medicine(self, medicine_data: Dict) -> int:
        """添加新药品"""
        if not self.connect():
            return -1
        
        try:
            self.cursor.execute('''
                INSERT INTO medicines (
                    name, generic_name, manufacturer, batch_number, expiry_date,
                    dosage_form, specification, usage, dosage, indications,
                    contraindications, precautions, storage_condition,
                    current_quantity, minimum_quantity, image_path, barcode, notes
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                medicine_data.get('name'),
                medicine_data.get('generic_name'),
                medicine_data.get('manufacturer'),
                medicine_data.get('batch_number'),
                medicine_data.get('expiry_date'),
                medicine_data.get('dosage_form'),
                medicine_data.get('specification'),
                medicine_data.get('usage'),
                medicine_data.get('dosage'),
                medicine_data.get('indications'),
                medicine_data.get('contraindications'),
                medicine_data.get('precautions'),
                medicine_data.get('storage_condition'),
                medicine_data.get('current_quantity', 0),
                medicine_data.get('minimum_quantity', 0),
                medicine_data.get('image_path'),
                medicine_data.get('barcode'),
                medicine_data.get('notes')
            ))
            self.connection.commit()
            return self.cursor.lastrowid
        except sqlite3.Error as e:
            print(f"添加药品失败: {e}")
            return -1
        finally:
            self.disconnect()
    
    def get_all_medicines(self) -> List[Dict]:
        """获取所有药品"""
        if not self.connect():
            return []
        
        try:
            self.cursor.execute('SELECT * FROM medicines ORDER BY name')
            rows = self.cursor.fetchall()
            return [dict(row) for row in rows]
        except sqlite3.Error as e:
            print(f"获取药品列表失败: {e}")
            return []
        finally:
            self.disconnect()
    
    def get_medicine(self, medicine_id: int) -> Optional[Dict]:
        """获取单个药品信息"""
        if not self.connect():
            return None
        
        try:
            self.cursor.execute('SELECT * FROM medicines WHERE id = ?', (medicine_id,))
            row = self.cursor.fetchone()
            return dict(row) if row else None
        except sqlite3.Error as e:
            print(f"获取药品信息失败: {e}")
            return None
        finally:
            self.disconnect()
    
    def search_medicines(self, keyword: str) -> List[Dict]:
        """搜索药品"""
        if not self.connect():
            return []
        
        try:
            search_pattern = f'%{keyword}%'
            self.cursor.execute('''
                SELECT * FROM medicines 
                WHERE name LIKE ? OR generic_name LIKE ? OR manufacturer LIKE ?
                ORDER BY name
            ''', (search_pattern, search_pattern, search_pattern))
            rows = self.cursor.fetchall()
            return [dict(row) for row in rows]
        except sqlite3.Error as e:
            print(f"搜索药品失败: {e}")
            return []
        finally:
            self.disconnect()
    
    def get_expiring_medicines(self, days: int = 30) -> List[Dict]:
        """获取即将过期的药品"""
        if not self.connect():
            return []
        
        try:
            today = date.today().isoformat()
            self.cursor.execute('''
                SELECT * FROM medicines 
                WHERE expiry_date IS NOT NULL AND expiry_date <= date(?, ?)
                ORDER BY expiry_date
            ''', (today, f'+{days} days'))
            rows = self.cursor.fetchall()
            return [dict(row) for row in rows]
        except sqlite3.Error as e:
            print(f"获取即将过期药品失败: {e}")
            return []
        finally:
            self.disconnect()
    
    def update_medicine(self, medicine_id: int, medicine_data: Dict) -> bool:
        """更新药品信息"""
        if not self.connect():
            return False
        
        try:
            self.cursor.execute('''
                UPDATE medicines 
                SET name=?, generic_name=?, manufacturer=?, batch_number=?, 
                    expiry_date=?, dosage_form=?, specification=?, usage=?, 
                    dosage=?, indications=?, contraindications=?, precautions=?,
                    storage_condition=?, current_quantity=?, minimum_quantity=?,
                    image_path=?, barcode=?, notes=?, updated_at=CURRENT_TIMESTAMP
                WHERE id=?
            ''', (
                medicine_data.get('name'),
                medicine_data.get('generic_name'),
                medicine_data.get('manufacturer'),
                medicine_data.get('batch_number'),
                medicine_data.get('expiry_date'),
                medicine_data.get('dosage_form'),
                medicine_data.get('specification'),
                medicine_data.get('usage'),
                medicine_data.get('dosage'),
                medicine_data.get('indications'),
                medicine_data.get('contraindications'),
                medicine_data.get('precautions'),
                medicine_data.get('storage_condition'),
                medicine_data.get('current_quantity', 0),
                medicine_data.get('minimum_quantity', 0),
                medicine_data.get('image_path'),
                medicine_data.get('barcode'),
                medicine_data.get('notes'),
                medicine_id
            ))
            self.connection.commit()
            return self.cursor.rowcount > 0
        except sqlite3.Error as e:
            print(f"更新药品失败: {e}")
            return False
        finally:
            self.disconnect()
    
    def delete_medicine(self, medicine_id: int) -> bool:
        """删除药品"""
        if not self.connect():
            return False
        
        try:
            # 先检查是否有关联的用药计划
            self.cursor.execute('SELECT COUNT(*) FROM medication_plans WHERE medicine_id = ?', (medicine_id,))
            count = self.cursor.fetchone()[0]
            if count > 0:
                print(f"无法删除药品：存在 {count} 个关联的用药计划")
                return False
            
            self.cursor.execute('DELETE FROM medicines WHERE id = ?', (medicine_id,))
            self.connection.commit()
            return self.cursor.rowcount > 0
        except sqlite3.Error as e:
            print(f"删除药品失败: {e}")
            return False
        finally:
            self.disconnect()
    
    # ==================== 用药计划操作 ====================
    
    def add_medication_plan(self, plan_data: Dict) -> int:
        """添加新用药计划"""
        if not self.connect():
            return -1
        
        try:
            self.cursor.execute('''
                INSERT INTO medication_plans (
                    member_id, medicine_id, dosage_per_time, dosage_unit,
                    times_per_day, time_advice, start_date, end_date,
                    is_active, remind_me, notes
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                plan_data.get('member_id'),
                plan_data.get('medicine_id'),
                plan_data.get('dosage_per_time'),
                plan_data.get('dosage_unit', '片'),
                plan_data.get('times_per_day'),
                plan_data.get('time_advice'),
                plan_data.get('start_date'),
                plan_data.get('end_date'),
                plan_data.get('is_active', 1),
                plan_data.get('remind_me', 1),
                plan_data.get('notes')
            ))
            self.connection.commit()
            return self.cursor.lastrowid
        except sqlite3.Error as e:
            print(f"添加用药计划失败: {e}")
            return -1
        finally:
            self.disconnect()
    
    def get_active_plans(self, member_id: int = None) -> List[Dict]:
        """获取有效的用药计划"""
        if not self.connect():
            return []
        
        try:
            if member_id:
                self.cursor.execute('''
                    SELECT mp.*, m.name as medicine_name, fm.name as member_name
                    FROM medication_plans mp
                    JOIN medicines m ON mp.medicine_id = m.id
                    JOIN family_members fm ON mp.member_id = fm.id
                    WHERE mp.is_active = 1 AND mp.member_id = ?
                    ORDER BY mp.created_at DESC
                ''', (member_id,))
            else:
                self.cursor.execute('''
                    SELECT mp.*, m.name as medicine_name, fm.name as member_name
                    FROM medication_plans mp
                    JOIN medicines m ON mp.medicine_id = m.id
                    JOIN family_members fm ON mp.member_id = fm.id
                    WHERE mp.is_active = 1
                    ORDER BY mp.created_at DESC
                ''')
            rows = self.cursor.fetchall()
            return [dict(row) for row in rows]
        except sqlite3.Error as e:
            print(f"获取用药计划失败: {e}")
            return []
        finally:
            self.disconnect()
    
    def get_plan(self, plan_id: int) -> Optional[Dict]:
        """获取单个用药计划"""
        if not self.connect():
            return None
        
        try:
            self.cursor.execute('''
                SELECT mp.*, m.name as medicine_name, fm.name as member_name
                FROM medication_plans mp
                JOIN medicines m ON mp.medicine_id = m.id
                JOIN family_members fm ON mp.member_id = fm.id
                WHERE mp.id = ?
            ''', (plan_id,))
            row = self.cursor.fetchone()
            return dict(row) if row else None
        except sqlite3.Error as e:
            print(f"获取用药计划失败: {e}")
            return None
        finally:
            self.disconnect()
    
    def update_medication_plan(self, plan_id: int, plan_data: Dict) -> bool:
        """更新用药计划"""
        if not self.connect():
            return False
        
        try:
            self.cursor.execute('''
                UPDATE medication_plans 
                SET member_id=?, medicine_id=?, dosage_per_time=?, dosage_unit=?,
                    times_per_day=?, time_advice=?, start_date=?, end_date=?,
                    is_active=?, remind_me=?, notes=?, updated_at=CURRENT_TIMESTAMP
                WHERE id=?
            ''', (
                plan_data.get('member_id'),
                plan_data.get('medicine_id'),
                plan_data.get('dosage_per_time'),
                plan_data.get('dosage_unit', '片'),
                plan_data.get('times_per_day'),
                plan_data.get('time_advice'),
                plan_data.get('start_date'),
                plan_data.get('end_date'),
                plan_data.get('is_active', 1),
                plan_data.get('remind_me', 1),
                plan_data.get('notes'),
                plan_id
            ))
            self.connection.commit()
            return self.cursor.rowcount > 0
        except sqlite3.Error as e:
            print(f"更新用药计划失败: {e}")
            return False
        finally:
            self.disconnect()
    
    # ==================== 用药记录操作 ====================
    
    def add_medication_record(self, record_data: Dict) -> int:
        """添加用药记录"""
        if not self.connect():
            return -1
        
        try:
            self.cursor.execute('''
                INSERT INTO medication_records (
                    member_id, medicine_id, plan_id, dosage_taken,
                    dosage_unit, is_skipped, is_late, notes
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                record_data.get('member_id'),
                record_data.get('medicine_id'),
                record_data.get('plan_id'),
                record_data.get('dosage_taken'),
                record_data.get('dosage_unit', '片'),
                record_data.get('is_skipped', 0),
                record_data.get('is_late', 0),
                record_data.get('notes')
            ))
            self.connection.commit()
            return self.cursor.lastrowid
        except sqlite3.Error as e:
            print(f"添加用药记录失败: {e}")
            return -1
        finally:
            self.disconnect()
    
    def get_medication_history(self, member_id: int = None, limit: int = 100) -> List[Dict]:
        """获取用药历史记录"""
        if not self.connect():
            return []
        
        try:
            if member_id:
                self.cursor.execute('''
                    SELECT mr.*, m.name as medicine_name, fm.name as member_name
                    FROM medication_records mr
                    JOIN medicines m ON mr.medicine_id = m.id
                    JOIN family_members fm ON mr.member_id = fm.id
                    WHERE mr.member_id = ?
                    ORDER BY mr.taken_at DESC
                    LIMIT ?
                ''', (member_id, limit))
            else:
                self.cursor.execute('''
                    SELECT mr.*, m.name as medicine_name, fm.name as member_name
                    FROM medication_records mr
                    JOIN medicines m ON mr.medicine_id = m.id
                    JOIN family_members fm ON mr.member_id = fm.id
                    ORDER BY mr.taken_at DESC
                    LIMIT ?
                ''', (limit,))
            rows = self.cursor.fetchall()
            return [dict(row) for row in rows]
        except sqlite3.Error as e:
            print(f"获取用药历史失败: {e}")
            return []
        finally:
            self.disconnect()
    
    # ==================== 提醒配置操作 ====================
    
    def add_reminder(self, reminder_data: Dict) -> int:
        """添加提醒配置"""
        if not self.connect():
            return -1
        
        try:
            self.cursor.execute('''
                INSERT INTO reminders (
                    plan_id, remind_time, is_enabled, sound_enabled, popup_enabled
                )
                VALUES (?, ?, ?, ?, ?)
            ''', (
                reminder_data.get('plan_id'),
                reminder_data.get('remind_time'),
                reminder_data.get('is_enabled', 1),
                reminder_data.get('sound_enabled', 1),
                reminder_data.get('popup_enabled', 1)
            ))
            self.connection.commit()
            return self.cursor.lastrowid
        except sqlite3.Error as e:
            print(f"添加提醒失败: {e}")
            return -1
        finally:
            self.disconnect()
    
    def get_enabled_reminders(self) -> List[Dict]:
        """获取所有启用的提醒"""
        if not self.connect():
            return []
        
        try:
            self.cursor.execute('''
                SELECT r.*, mp.member_id, mp.medicine_id, m.name as medicine_name, 
                       fm.name as member_name, mp.dosage_per_time, mp.dosage_unit
                FROM reminders r
                JOIN medication_plans mp ON r.plan_id = mp.id
                JOIN medicines m ON mp.medicine_id = m.id
                JOIN family_members fm ON mp.member_id = fm.id
                WHERE r.is_enabled = 1 AND mp.is_active = 1
            ''')
            rows = self.cursor.fetchall()
            return [dict(row) for row in rows]
        except sqlite3.Error as e:
            print(f"获取提醒列表失败: {e}")
            return []
        finally:
            self.disconnect()
    
    def update_reminder_time(self, reminder_id: int):
        """更新提醒时间"""
        if not self.connect():
            return False
        
        try:
            self.cursor.execute('''
                UPDATE reminders 
                SET last_reminded_at = CURRENT_TIMESTAMP
                WHERE id = ?
            ''', (reminder_id,))
            self.connection.commit()
            return True
        except sqlite3.Error as e:
            print(f"更新提醒时间失败: {e}")
            return False
        finally:
            self.disconnect()
    
    # ==================== 药品图片操作（用于CV识别） ====================
    
    def add_medicine_image(self, image_data: Dict) -> int:
        """添加药品图片记录"""
        if not self.connect():
            return -1
        
        try:
            features = image_data.get('features')
            if features and isinstance(features, dict):
                features = json.dumps(features, ensure_ascii=False)
            
            self.cursor.execute('''
                INSERT INTO medicine_images (medicine_id, image_path, image_hash, features)
                VALUES (?, ?, ?, ?)
            ''', (
                image_data.get('medicine_id'),
                image_data.get('image_path'),
                image_data.get('image_hash'),
                features
            ))
            self.connection.commit()
            return self.cursor.lastrowid
        except sqlite3.Error as e:
            print(f"添加药品图片失败: {e}")
            return -1
        finally:
            self.disconnect()
    
    def get_all_medicine_images(self) -> List[Dict]:
        """获取所有药品图片记录"""
        if not self.connect():
            return []
        
        try:
            self.cursor.execute('SELECT * FROM medicine_images')
            rows = self.cursor.fetchall()
            result = []
            for row in rows:
                row_dict = dict(row)
                # 解析features
                if row_dict.get('features'):
                    try:
                        row_dict['features'] = json.loads(row_dict['features'])
                    except:
                        pass
                result.append(row_dict)
            return result
        except sqlite3.Error as e:
            print(f"获取药品图片列表失败: {e}")
            return []
        finally:
            self.disconnect()
