import os
from dotenv import load_dotenv

load_dotenv()

# إعدادات البوت
BOT_TOKEN = os.getenv('BOT_TOKEN')

# إعدادات التحذيرات
MAX_WARNINGS = 3
WARNING_MESSAGE = "⚠️ تحذير: يُرجى عدم استخدام ألفاظ غير مناسبة في المحادثة"
KICK_MESSAGE = "❌ تم طردك من المجموعة بسبب تكرار استخدام ألفاظ غير مناسبة"
MUTE_DURATION = 300  # 5 دقائق بالثانية

# إعدادات الملفات
WARNINGS_DB_FILE = 'warnings.json'
VIOLATIONS_LOG_FILE = 'violations_log.json'
BAD_WORDS_FILE = 'bad_words.txt'
