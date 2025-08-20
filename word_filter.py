import re
import os
from config import BAD_WORDS_FILE

class WordFilter:
    def __init__(self):
        self.bad_words_file = BAD_WORDS_FILE
        self.bad_words = self.load_bad_words()
        self.whitelist = []  # كلمات مستثناة يمكنك إضافتها لاحقاً
    
    def load_bad_words(self):
        """تحميل قائمة الكلمات المحظورة من الملف"""
        if not os.path.exists(self.bad_words_file):
            # إنشاء ملف فارغ إذا لم يكن موجود
            with open(self.bad_words_file, 'w', encoding='utf-8') as file:
                file.write("# ضع الكلمات المحظورة هنا، كل كلمة في سطر منفصل\n")
            return set()
        
        try:
            with open(self.bad_words_file, 'r', encoding='utf-8') as file:
                words = []
                for line in file:
                    line = line.strip()
                    # تجاهل الأسطر الفارغة والتعليقات
                    if line and not line.startswith('#'):
                        words.append(line.lower())
                return set(words)
        except Exception as e:
            print(f"خطأ في قراءة ملف الكلمات المحظورة: {e}")
            return set()
    
    def save_bad_words(self):
        """حفظ قائمة الكلمات المحظورة في الملف"""
        try:
            with open(self.bad_words_file, 'w', encoding='utf-8') as file:
                file.write("# قائمة الكلمات المحظورة - تم التحديث تلقائياً\n")
                file.write("# كل كلمة في سطر منفصل\n\n")
                for word in sorted(self.bad_words):
                    file.write(f"{word}\n")
        except Exception as e:
            print(f"خطأ في حفظ ملف الكلمات المحظورة: {e}")
    
    def add_bad_word(self, word):
        """إضافة كلمة جديدة للقائمة المحظورة"""
        word = word.lower().strip()
        if word and word not in self.bad_words:
            self.bad_words.add(word)
            self.save_bad_words()
            return True
        return False
    
    def remove_bad_word(self, word):
        """حذف كلمة من القائمة المحظورة"""
        word = word.lower().strip()
        if word in self.bad_words:
            self.bad_words.remove(word)
            self.save_bad_words()
            return True
        return False
    
    def clean_text(self, text):
        """تنظيف النص من الرموز والأرقام"""
        if not text:
            return ""
        
        # إزالة الرموز والأرقام والروابط
        text = re.sub(r'http[s]?://(?:[a-zA-Z]|[0-9]|[$-_@.&+]|[!*\\(\\),]|(?:%[0-9a-fA-F][0-9a-fA-F]))+', '', text)
        text = re.sub(r'[^\u0600-\u06FF\u0750-\u077F\u08A0-\u08FF\uFB50-\uFDFF\uFE70-\uFEFF\w\s]', ' ', text)
        text = re.sub(r'\d+', ' ', text)  # إزالة الأرقام
        text = re.sub(r'\s+', ' ', text)  # دمج المسافات المتعددة
        
        return text.lower().strip()
    
    def check_message(self, text):
        """فحص الرسالة للبحث عن كلمات محظورة"""
        if not text or not self.bad_words:
            return None
        
        # تنظيف النص
        clean_text = self.clean_text(text)
        if not clean_text:
            return None
        
        # تقسيم النص إلى كلمات
        words = clean_text.split()
        
        # البحث الدقيق عن الكلمات
        for word in words:
            if word in self.bad_words and word not in self.whitelist:
                return word
        
        # البحث عن كلمات جزئية (جزء من كلمة أكبر)
        for bad_word in self.bad_words:
            if len(bad_word) >= 3 and bad_word in clean_text:  # فقط الكلمات 3 أحرف أو أكثر
                if bad_word not in self.whitelist:
                    return bad_word
        
        return None
    
    def get_bad_words_count(self):
        """عدد الكلمات المحظورة"""
        return len(self.bad_words)
    
    def get_bad_words_list(self):
        """قائمة الكلمات المحظورة (للمشرفين فقط)"""
        return sorted(list(self.bad_words))
    
    def reload_words(self):
        """إعادة تحميل الكلمات من الملف"""
        self.bad_words = self.load_bad_words()
        return len(self.bad_words)
    
    def add_to_whitelist(self, word):
        """إضافة كلمة للقائمة البيضاء (مستثناة من الفلترة)"""
        word = word.lower().strip()
        if word and word not in self.whitelist:
            self.whitelist.append(word)
            return True
        return False
    
    def remove_from_whitelist(self, word):
        """حذف كلمة من القائمة البيضاء"""
        word = word.lower().strip()
        if word in self.whitelist:
            self.whitelist.remove(word)
            return True
        return False
