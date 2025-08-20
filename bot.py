import logging
import time
from telegram import Update, ChatPermissions
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes
from telegram.constants import ChatMemberStatus
from telegram.error import TelegramError

from config import *
from database import DatabaseManager
from word_filter import WordFilter

# إعداد التسجيل
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# إنشاء كائنات المساعدة
db = DatabaseManager()
word_filter = WordFilter()

class WarningBot:
    def __init__(self):
        self.application = Application.builder().token(BOT_TOKEN).build()
        self.setup_handlers()
    
    def setup_handlers(self):
        """إعداد معالجات الأوامر والرسائل"""
        # الأوامر العامة
        self.application.add_handler(CommandHandler("start", self.start))
        self.application.add_handler(CommandHandler("help", self.help_command))
        self.application.add_handler(CommandHandler("warnings", self.check_warnings))
        
        # أوامر المشرفين
        self.application.add_handler(CommandHandler("reset", self.reset_warnings))
        self.application.add_handler(CommandHandler("addword", self.add_bad_word))
        self.application.add_handler(CommandHandler("removeword", self.remove_bad_word))
        self.application.add_handler(CommandHandler("stats", self.show_stats))
        self.application.add_handler(CommandHandler("listwords", self.list_bad_words))
        self.application.add_handler(CommandHandler("reload", self.reload_words))
        
        # معالج الرسائل
        self.application.add_handler(MessageHandler(
            filters.TEXT & ~filters.COMMAND, 
            self.check_message
        ))
    
    async def start(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """رسالة البداية"""
        message = """
🤖 مرحباً! أنا بوت مراقبة الألفاظ النابية

📋 وظائفي:
• مراقبة الرسائل تلقائياً
• تحذير المستخدمين من الألفاظ غير المناسبة
• كتم وطرد المخالفين بعد التحذيرات
• إحصائيات مفصلة للمشرفين

⚙️ للاستخدام:
1. اجعلني مشرف في المجموعة
2. أعطني صلاحيات: حذف الرسائل، حظر المستخدمين
3. ابدأ بإضافة الكلمات المحظورة: /addword

📊 الأوامر:
/help - عرض المساعدة التفصيلية
/warnings - عرض تحذيراتك
        """
        await update.message.reply_text(message)
    
    async def help_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """أمر المساعدة"""
        is_admin = await self.is_admin(update, context)
        
        help_text = """
🤖 بوت مراقبة الألفاظ النابية

📊 الأوامر العامة:
/start - رسالة الترحيب
/help - عرض هذه المساعدة
/warnings - عرض عدد تحذيراتك

⚙️ كيف يعمل البوت:
• يراقب جميع الرسائل تلقائياً
• يحذف الرسائل التي تحتوي على ألفاظ محظورة
• يرسل تحذير للمستخدم (حد أقصى 3 تحذيرات)
• التحذير الثالث = كتم لمدة 5 دقائق
• التحذير الرابع = طرد من المجموعة
        """
        
        if is_admin:
            admin_help = """

👑 أوامر المشرفين فقط:
/addword [كلمة] - إضافة كلمة محظورة
/removeword [كلمة] - حذف كلمة من القائمة
/listwords - عرض الكلمات المحظورة
/reset - إعادة تعيين تحذيرات مستخدم (رد على رسالته)
/stats - إحصائيات المجموعة
/reload - إعادة تحميل قائمة الكلمات

💡 نصائح:
• أضف البوت كمشرف مع صلاحيات كاملة
• استخدم /addword لإضافة كلمات محظورة
• راقب الإحصائيات بـ /stats
            """
            help_text += admin_help
        
        await update.message.reply_text(help_text)
    
    async def is_admin(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """فحص إذا كان المستخدم مشرف"""
        user_id = update.effective_user.id
        chat_id = update.effective_chat.id
        
        # في المحادثات الخاصة، الجميع مشرف
        if update.effective_chat.type == 'private':
            return True
        
        try:
            member = await context.bot.get_chat_member(chat_id, user_id)
            return member.status in [ChatMemberStatus.ADMINISTRATOR, ChatMemberStatus.OWNER]
        except Exception:
            return False
    
    async def check_message(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """فحص الرسائل للبحث عن كلمات محظورة"""
        if not update.message or not update.message.text:
            return
        
        user = update.effective_user
        chat = update.effective_chat
        message_text = update.message.text
        
        # تجاهل المحادثات الخاصة والقنوات والبوتات
        if chat.type == 'private' or chat.type == 'channel' or user.is_bot:
            return
        
        # تجاهل المشرفين
        if await self.is_admin(update, context):
            return
        
        # فحص الرسالة
        violated_word = word_filter.check_message(message_text)
        
        if violated_word:
            try:
                # حذف الرسالة أولاً
                await update.message.delete()
                
                # إضافة تحذير
                warning_count = db.add_warning(
                    user.id, 
                    chat.id, 
                    user.username or user.first_name
                )
                
                # تسجيل الانتهاك
                db.log_violation(
                    user.id, 
                    chat.id, 
                    user.username or user.first_name,
                    violated_word,
                    message_text
                )
                
                # معالجة التحذير
                await self.handle_warning(update, context, user, warning_count, violated_word)
                
            except TelegramError as e:
                logger.error(f"خطأ في معالجة الرسالة: {e}")
    
    async def handle_warning(self, update, context, user, warning_count, violated_word):
        """معالجة التحذيرات والإجراءات"""
        chat_id = update.effective_chat.id
        user_mention = user.mention_html()
        
        if warning_count < MAX_WARNINGS:
            # تحذير عادي
            warning_text = (
                f"⚠️ تحذير للمستخدم {user_mention}\n"
                f"📝 السبب: استخدام كلمة غير مناسبة\n"
                f"🔢 عدد التحذيرات: {warning_count}/{MAX_WARNINGS}\n\n"
                f"💡 {WARNING_MESSAGE}"
            )
            
            warning_msg = await context.bot.send_message(
                chat_id, 
                warning_text, 
                parse_mode='HTML'
            )
            
            # حذف رسالة التحذير بعد 10 ثواني
            context.job_queue.run_once(
                self.delete_message, 
                10, 
                data={'chat_id': chat_id, 'message_id': warning_msg.message_id}
            )
        
        elif warning_count == MAX_WARNINGS:
            # كتم المستخدم
            try:
                until_date = int(time.time()) + MUTE_DURATION
                await context.bot.restrict_chat_member(
                    chat_id,
                    user.id,
                    permissions=ChatPermissions(can_send_messages=False),
                    until_date=until_date
                )
                
                mute_text = (
                    f"🔇 تم كتم {user_mention} لمدة {MUTE_DURATION//60} دقيقة\n"
                    f"📝 السبب: الوصول للحد الأقصى من التحذيرات ({MAX_WARNINGS})\n"
                    f"⏰ سيتم إلغاء الكتم تلقائياً"
                )
                await context.bot.send_message(
                    chat_id, 
                    mute_text, 
                    parse_mode='HTML'
                )
                
            except TelegramError as e:
                logger.error(f"خطأ في كتم المستخدم: {e}")
        
        else:
            # طرد المستخدم
            try:
                await context.bot.ban_chat_member(chat_id, user.id)
                # إلغاء الحظر فوراً (طرد بدون حظر دائم)
                await context.bot.unban_chat_member(chat_id, user.id)
                
                kick_text = (
                    f"❌ تم طرد {user_mention} من المجموعة\n"
                    f"📝 السبب: تجاوز الحد الأقصى للتحذيرات\n"
                    f"💬 يمكن إعادة إضافته من قبل المشرفين"
                )
                await context.bot.send_message(
                    chat_id, 
                    kick_text, 
                    parse_mode='HTML'
                )
                
            except TelegramError as e:
                logger.error(f"خطأ في طرد المستخدم: {e}")
    
    async def delete_message(self, context: ContextTypes.DEFAULT_TYPE):
        """حذف رسالة بعد فترة زمنية"""
        job_data = context.job.data
        try:
            await context.bot.delete_message(
                chat_id=job_data['chat_id'],
                message_id=job_data['message_id']
            )
        except:
            pass  # تجاهل الأخطاء إذا كانت الرسالة محذوفة مسبقاً
    
    async def check_warnings(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """عرض عدد التحذيرات للمستخدم"""
        user_id = update.effective_user.id
        chat_id = update.effective_chat.id
        
        if update.effective_chat.type == 'private':
            await update.message.reply_text("⚠️ هذا الأمر يعمل في المجموعات فقط")
            return
        
        warnings = db.get_warnings(user_id, chat_id)
        
        if warnings == 0:
            text = "✅ ممتاز! ليس لديك أي تحذيرات"
        else:
            text = f"📊 لديك {warnings} تحذير من أصل {MAX_WARNINGS}"
            if warnings >= MAX_WARNINGS:
                text += "\n⚠️ لقد وصلت للحد الأقصى!"
        
        await update.message.reply_text(text)
    
    async def reset_warnings(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """إعادة تعيين تحذيرات مستخدم (للمشرفين)"""
        if not await self.is_admin(update, context):
            await update.message.reply_text("⛔ هذا الأمر متاح للمشرفين فقط")
            return
        
        if update.message.reply_to_message:
            target_user = update.message.reply_to_message.from_user
            chat_id = update.effective_chat.id
            
            if db.reset_warnings(target_user.id, chat_id):
                text = f"✅ تم إعادة تعيين تحذيرات {target_user.mention_html()}"
                await update.message.reply_text(text, parse_mode='HTML')
            else:
                await update.message.reply_text("ℹ️ المستخدم ليس لديه تحذيرات")
        else:
            await update.message.reply_text("⚠️ يجب الرد على رسالة المستخدم المراد إعادة تعيين تحذيراته")
    
    async def add_bad_word(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """إضافة كلمة محظورة (للمشرفين)"""
        if not await self.is_admin(update, context):
            await update.message.reply_text("⛔ هذا الأمر متاح للمشرفين فقط")
            return
        
        if not context.args:
            await update.message.reply_text(
                "⚠️ يجب كتابة الكلمة المراد إضافتها\n"
                "مثال: /addword كلمة_سيئة"
            )
            return
        
        word = ' '.join(context.args)
        if word_filter.add_bad_word(word):
            await update.message.reply_text(f"✅ تم إضافة الكلمة بنجاح: {word}")
        else:
            await update.message.reply_text(f"⚠️ الكلمة موجودة مسبقاً: {word}")
    
    async def remove_bad_word(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """حذف كلمة محظورة (للمشرفين)"""
        if not await self.is_admin(update, context):
            await update.message.reply_text("⛔ هذا الأمر متاح للمشرفين فقط")
            return
        
        if not context.args:
            await update.message.reply_text(
                "⚠️ يجب كتابة الكلمة المراد حذفها\n"
                "مثال: /removeword كلمة_سيئة"
            )
            return
        
        word = ' '.join(context.args)
        if word_filter.remove_bad_word(word):
            await update.message.reply_text(f"✅ تم حذف الكلمة بنجاح: {word}")
        else:
            await update.message.reply_text(f"⚠️ الكلمة غير موجودة: {word}")
    
    async def list_bad_words(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """عرض قائمة الكلمات المحظورة (للمشرفين)"""
        if not await self.is_admin(update, context):
            await update.message.reply_text("⛔ هذا الأمر متاح للمشرفين فقط")
            return
        
        words_list = word_filter.get_bad_words_list()
        
        if not words_list:
            text = "📝 قائمة الكلمات المحظورة فارغة\nاستخدم /addword لإضافة كلمات"
        else:
            text = f"📝 قائمة الكلمات المحظورة ({len(words_list)} كلمة):\n\n"
            # عرض أول 20 كلمة فقط لتجنب الرسائل الطويلة
            for i, word in enumerate(words_list[:20]):
                text += f"{i+1}. {word}\n"
            
            if len(words_list) > 20:
                text += f"\n... و {len(words_list)-20} كلمة أخرى"
        
        await update.message.reply_text(text)
    
    async def show_stats(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """عرض إحصائيات البوت (للمشرفين)"""
        if not await self.is_admin(update, context):
            await update.message.reply_text("⛔ هذا الأمر متاح للمشرفين فقط")
            return
        
        chat_id = update.effective_chat.id
        if update.effective_chat.type == 'private':
            await update.message.reply_text("⚠️ هذا الأمر يعمل في المجموعات فقط")
            return
        
        stats = db.get_chat_stats(chat_id)
        words_count = word_filter.get_bad_words_count()
        
        stats_text = f"""
📊 إحصائيات المجموعة:

👥 المستخدمون المحذَّرون: {stats['total_users_warned']}
⚠️ إجمالي التحذيرات: {stats['total_warnings']}  
📝 إجمالي الانتهاكات: {stats['total_violations']}
🚫 الكلمات المحظورة: {words_count}

💡 استخدم /listwords لعرض الكلمات المحظورة
        """
        
        await update.message.reply_text(stats_text)
    
    async def reload_words(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """إعادة تحميل قائمة الكلمات من الملف"""
        if not await self.is_admin(update, context):
            await update.message.reply_text("⛔ هذا الأمر متاح للمشرفين فقط")
            return
        
        count = word_filter.reload_words()
        await update.message.reply_text(f"✅ تم إعادة تحميل {count} كلمة محظورة من الملف")
    
    def run(self):
        """تشغيل البوت"""
        print("🤖 جاري بدء تشغيل بوت مراقبة الألفاظ النابية...")
        print(f"📝 عدد الكلمات المحظورة المحملة: {word_filter.get_bad_words_count()}")
        self.application.run_polling(allowed_updates=Update.ALL_TYPES)

# تشغيل البوت
if __name__ == '__main__':
    if not BOT_TOKEN:
        print("❌ خطأ: لم يتم العثور على BOT_TOKEN في ملف .env")
        print("تأكد من إضافة الـ Token في ملف .env")
        exit(1)
    
    try:
        bot = WarningBot()
        bot.run()
    except KeyboardInterrupt:
        print("\n⏹️ تم إيقاف البوت")
    except Exception as e:
        print(f"❌ خطأ في تشغيل البوت: {e}")
