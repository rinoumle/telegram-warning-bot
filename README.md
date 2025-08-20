# Telegram Warning Bot

🤖 بوت تلغرام لمراقبة الألفاظ النابية في المجموعات

## الميزات
- مراقبة تلقائية للرسائل
- نظام تحذيرات متدرج (3 تحذيرات)
- كتم تلقائي (5 دقائق) بعد 3 تحذيرات
- طرد تلقائي بعد 4 تحذيرات
- أوامر إدارية للمشرفين

## التثبيت

1. استنساخ المشروع:
```bash
git clone https://github.com/yourusername/telegram-warning-bot.git
cd telegram-warning-botتثبيت المتطلبات:pip install -r requirements.txtإنشاء ملف .env:BOT_TOKEN=your_bot_token_hereإضافة الكلمات المحظورة في bad_words.txtتشغيل البوت:python bot.pyالأوامر/start - رسالة الترحيب/help - المساعدة/warnings - عرض تحذيراتك/addword - إضافة كلمة محظورة (مشرفين)/stats - الإحصائيات (مشرفين)
