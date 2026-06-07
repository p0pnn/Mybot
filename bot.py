import os
import asyncio
import glob
import logging
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes
from telegram.error import TelegramError
from yt_dlp import YoutubeDL

# تفعيل نظام تسجيل الأخطاء داخلياً بدلاً من إطفاء البوت
logging.basicConfig(format='%(asctime)s - %(name)s - %(levelname)s - %(message)s', level=logging.INFO)
logger = logging.getLogger(__name__)

# ----------------- إعدادات البوت (تعديل مهم) -----------------
BOT_TOKEN = "8963371534:AAHaYJzFHqqWp3oyqF_mhHjVrAkoOkriJSE"
CHANNEL_USERNAME = "@fot_sprd"  # معرف قناتك مع الـ @
# -----------------------------------------------------------

# دالة التحقق من الاشتراك الإجباري - محمية من الكراش
async def check_subscription(user_id: int, context: ContextTypes.DEFAULT_TYPE) -> bool:
    try:
        member = await context.bot.get_chat_member(chat_id=CHANNEL_USERNAME, user_id=user_id)
        if member.status in ['member', 'administrator', 'creator']:
            return True
    except Exception as e:
        logger.error("Error checking subscription: " + str(e))
        return True 
    return False

# أمر البدء /start - محمي من الكراش
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        user = update.effective_user
        if await check_subscription(user.id, context):
            await update.message.reply_text(
                f"أهلاً بك {user.first_name} في بوت التحميل العالمي السريع! ⚡\n\n"
                "أرسل لي أي رابط من (تيك توك، إنستغرام، يوتيوب، تويتر X، فيسبوك) وسأقوم بتحميله فوراً."
            )
        else:
            keyboard = [[InlineKeyboardButton("اضغط هنا للاشتراك بالقناة 📢", url=f"https://t.me/{CHANNEL_USERNAME.strip('@')}")]]
            reply_markup = InlineKeyboardMarkup(keyboard)
            await update.message.reply_text(
                f"عذراً عزيزي {user.first_name}، يجب عليك الاشتراك في القناة أولاً لتتمكن من استخدام البوت!",
                reply_markup=reply_markup
            )
    except Exception as e:
        logger.error("Error in start command: " + str(e))

# دالة معالجة التحميل الشاملة والسريعة
async def handle_download(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        user_id = update.effective_user.id
        url = update.message.text

        if not await check_subscription(user_id, context):
            keyboard = [[InlineKeyboardButton("اضغط هنا للاشتراك بالقناة 📢", url=f"https://t.me/{CHANNEL_USERNAME.strip('@')}")]]
            reply_markup = InlineKeyboardMarkup(keyboard)
            await update.message.reply_text("تنبيه! يرجى الاشتراك في القناة أولاً لإستخدام البوت:", reply_markup=reply_markup)
            return

        if not url.startswith(("http://", "https://")):
            await update.message.reply_text("الرجاء إرسال رابط صحيح يبدأ بـ http أو https.")
            return

        status_message = await update.message.reply_text("جاري التحميل بأقصى سرعة... انتظر قليلاً ⏳")

        # إعدادات عالمية فائقة السرعة وتدعم تويتر وتيك توك وكل المواقع
        ydl_opts = {
            'format': 'best',  # جلب أفضل جودة جاهزة مباشرة لتسريع العملية
            'outtmpl': f'downloads/{user_id}_%(id)s.%(ext)s',
            'quiet': True,
            'no_warnings': True,
            'ignoreerrors': True,         # تخطي قيود المحتوى الحساس والأخطاء البسيطة
            'nocheckcertificate': True,   # تسريع الاتصال عبر تخطي فحص الأمان الزائد
            'no_color': True,             # تنظيف نصوص الخطأ من الأكواد الغريبة
            'add_header': [
                'Accept-Language: en-US,en;q=0.9',
            ],
            'extractor_args': {
                'tiktok': {
                    'web_hostname': 't.tiktok.com',
                    'app_version': '24.1.3'
                },
                'twitter': {
                    'api': 'graphql'       # استخدام نظام متطور لسحب فيديوهات تويتر (X)
                }
            },
            'http_headers': {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36',
            },
        }

        def download_content():
            with YoutubeDL(ydl_opts) as ydl:
                return ydl.extract_info(url, download=True)

        try:
            # تنفيذ التحميل في الخلفية بسرعة
            info = await asyncio.to_thread(download_content)
            
            # جلب الملف المحمل الخاص بالمستخدم
            downloaded_files = glob.glob(f'downloads/{user_id}_*')

            if not downloaded_files:
                await status_message.edit_text("❌ فشل العثور على الملف. تأكد من أن الرابط عام وليس لحساب خاص.")
                return

            await status_message.edit_text("جاري إرسال الملف إليك... 🚀")

            for file_path in downloaded_files:
                ext = os.path.splitext(file_path)[1].lower()
                
                with open(file_path, 'rb') as file:
                    if ext in ['.jpg', '.jpeg', '.png', '.webp']:
                        await update.message.reply_photo(photo=file, caption="تم تحميل الصورة بنجاح! ✅")
                    elif ext in ['.mp3', '.m4a', '.wav']:
                        await update.message.reply_audio(audio=file, caption="تم تحميل الصوت بنجاح! ✅")
                    else:
                        await update.message.reply_video(video=file, caption="تم تحميل الفيديو بنجاح! ✅")

                # مسح الملف فوراً للحفاظ على مساحة الموبايل
                if os.path.exists(file_path):
                    os.remove(file_path)

            await status_message.delete()

        except Exception as download_error:
            logger.error("Download error: " + str(download_error))
            err_msg = str(download_error)[:100]
            await status_message.edit_text(f"❌ عذراً، واجهت مشكلة مع هذا الرابط.\nالسبب:\n`{err_msg}`")

    except Exception as global_error:
        logger.error("Global error: " + str(global_error))

def main():
    try:
        if not os.path.exists('downloads'):
            os.makedirs('downloads')

        application = Application.builder().token(BOT_TOKEN).build()
        application.add_handler(CommandHandler("start", start))
        application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_download))

        print("The Ultimate Bot is running successfully...")
        application.run_polling()
    except Exception as main_error:
        print("Main engine error: " + str(main_error))

if __name__ == '__main__':
    main()
