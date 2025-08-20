import json
import os
from datetime import datetime
from config import WARNINGS_DB_FILE, VIOLATIONS_LOG_FILE

class DatabaseManager:
    def __init__(self):
        self.warnings_file = WARNINGS_DB_FILE
        self.violations_file = VIOLATIONS_LOG_FILE
        self.init_files()
    
    def init_files(self):
        """إنشاء الملفات إذا لم تكن موجودة"""
        if not os.path.exists(self.warnings_file):
            self.save_json(self.warnings_file, {})
        
        if not os.path.exists(self.violations_file):
            self.save_json(self.violations_file, [])
    
    def load_json(self, filename):
        """قراءة ملف JSON"""
        try:
            with open(filename, 'r', encoding='utf-8') as file:
                return json.load(file)
        except (FileNotFoundError, json.JSONDecodeError):
            return {} if filename == self.warnings_file else []
    
    def save_json(self, filename, data):
        """حفظ البيانات في ملف JSON"""
        with open(filename, 'w', encoding='utf-8') as file:
            json.dump(data, file, ensure_ascii=False, indent=2)
    
    def get_user_key(self, user_id, chat_id):
        """إنشاء مفتاح فريد للمستخدم في المحادثة"""
        return f"{chat_id}_{user_id}"
    
    def add_warning(self, user_id, chat_id, username=None):
        """إضافة تحذير للمستخدم"""
        warnings_data = self.load_json(self.warnings_file)
        user_key = self.get_user_key(user_id, chat_id)
        
        if user_key in warnings_data:
            # تحديث عدد التحذيرات
            warnings_data[user_key]['warning_count'] += 1
            warnings_data[user_key]['total_violations'] += 1
            warnings_data[user_key]['last_warning'] = datetime.now().isoformat()
        else:
            # إضافة مستخدم جديد
            warnings_data[user_key] = {
                'user_id': user_id,
                'chat_id': chat_id,
                'username': username or 'Unknown',
                'warning_count': 1,
                'total_violations': 1,
                'first_warning': datetime.now().isoformat(),
                'last_warning': datetime.now().isoformat()
            }
        
        self.save_json(self.warnings_file, warnings_data)
        return warnings_data[user_key]['warning_count']
    
    def get_warnings(self, user_id, chat_id):
        """الحصول على عدد تحذيرات المستخدم"""
        warnings_data = self.load_json(self.warnings_file)
        user_key = self.get_user_key(user_id, chat_id)
        
        if user_key in warnings_data:
            return warnings_data[user_key]['warning_count']
        return 0
    
    def reset_warnings(self, user_id, chat_id):
        """إعادة تعيين تحذيرات المستخدم"""
        warnings_data = self.load_json(self.warnings_file)
        user_key = self.get_user_key(user_id, chat_id)
        
        if user_key in warnings_data:
            warnings_data[user_key]['warning_count'] = 0
            warnings_data[user_key]['last_reset'] = datetime.now().isoformat()
            self.save_json(self.warnings_file, warnings_data)
            return True
        return False
    
    def log_violation(self, user_id, chat_id, username, violated_word, message_text):
        """تسجيل انتهاك في السجل"""
        violations_data = self.load_json(self.violations_file)
        
        violation_entry = {
            'user_id': user_id,
            'chat_id': chat_id,
            'username': username or 'Unknown',
            'violated_word': violated_word,
            'message_text': message_text[:100],  # أول 100 حرف فقط
            'timestamp': datetime.now().isoformat()
        }
        
        violations_data.append(violation_entry)
        
        # الاحتفاظ بآخر 1000 انتهاك فقط لتوفير المساحة
        if len(violations_data) > 1000:
            violations_data = violations_data[-1000:]
        
        self.save_json(self.violations_file, violations_data)
    
    def get_chat_stats(self, chat_id):
        """إحصائيات المحادثة"""
        warnings_data = self.load_json(self.warnings_file)
        violations_data = self.load_json(self.violations_file)
        
        chat_warnings = {k: v for k, v in warnings_data.items() if v['chat_id'] == chat_id}
        chat_violations = [v for v in violations_data if v['chat_id'] == chat_id]
        
        total_users = len(chat_warnings)
        total_warnings = sum(user['warning_count'] for user in chat_warnings.values())
        total_violations = len(chat_violations)
        
        return {
            'total_users_warned': total_users,
            'total_warnings': total_warnings,
            'total_violations': total_violations,
            'chat_id': chat_id
        }
