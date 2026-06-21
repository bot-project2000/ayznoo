import asyncio, logging, os
from datetime import datetime, timedelta
from aiogram import Bot, Dispatcher, BaseMiddleware
from aiogram.fsm.storage.memory import MemoryStorage 
from aiogram.types import Message
from config import BOT_TOKEN

# --- الاستيرادات للنظام الاحترافي ---
from db_core import init_db 
from database import get_expired_accounts, delete_from_pending, check_72_hours_task

# استيراد الروترات والهاندلرز
from handlers import router 
from admin_handlers import admin_router
from fb_2fa_logic import fb_2fa_router
from fb_wif_2fa_router import fb_wif_router
from fb_logic import re_check_in_browser, fb_cookies_router

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(message)s')

# --- Middleware المحدث ---
class DebugMiddleware(BaseMiddleware):
    async def __call__(self, handler, event, data):
        if isinstance(event, Message) and event.text:
            print(f"DEBUG: البوت استلم نص من {event.from_user.id}: '{event.text}'")
        return await handler(event, data)

# --- المجدولات (Schedulers) ---
async def scheduler():
    while True:
        now = datetime.now()
        target = now.replace(hour=0, minute=0, second=0, microsecond=0) + timedelta(days=1)
        await asyncio.sleep((target - now).total_seconds())
        print("✅ تم تصفير الإحصائيات اليومية بنجاح.")

async def final_check_scheduler(bot: Bot):
    while True:
        try:
            # تنفيذ الفحص التلقائي الجديد
            await check_72_hours_task()
            
            # الفحص القديم (كل ساعة)
            await asyncio.sleep(3600) 
            expired = get_expired_accounts()
            if expired:
                for entry_id, user_id, acc_type, cookies, fn, ln, expiry in expired:
                    status = await re_check_in_browser(cookies)
                    path = f"accounts/final_reports/{datetime.now().strftime('%Y-%m-%d')}/{status}"
                    os.makedirs(path, exist_ok=True)
                    with open(f"{path}/{status}_report.txt", "a", encoding="utf-8") as f:
                        f.write(f"{user_id} | {fn} {ln} | {cookies}\n")
                    delete_from_pending(entry_id)
                await bot.send_message(1317387414, "📊 تم الانتهاء من فحص الحسابات (72 ساعة).")
        except Exception as e:
            logging.error(f"خطأ في المجدول: {e}")
            await asyncio.sleep(60)

# --- الدالة الرئيسية ---
async def main():
    # استدعاء دالة بناء الجداول الجديدة من db_core
    await init_db()  
    
    bot = Bot(token=BOT_TOKEN)
    dp = Dispatcher(storage=MemoryStorage())
    
    # تسجيل الـ Middleware
    dp.message.middleware(DebugMiddleware())

    # --- ترتيب الروترات: وضعنا روتر الهاندلرز الأساسي (router) في البداية لضمان عمل الكيبورد ---
    dp.include_router(router) 
    dp.include_router(admin_router)
    dp.include_router(fb_2fa_router)
    dp.include_router(fb_wif_router)
    dp.include_router(fb_cookies_router)
    
    # تشغيل المهام الخلفية
    asyncio.create_task(scheduler())
    asyncio.create_task(final_check_scheduler(bot))
    
    print("⚡ البوت يعمل الآن بكامل طاقته مع القاعدة الجديدة.")
    
    # بدء التشغيل
    try:
        await bot.delete_webhook(drop_pending_updates=True)
        await dp.start_polling(bot)
    except Exception as e:
        logging.error(f"حدث خطأ في التشغيل: {e}")
    finally:
        await bot.session.close()

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        print("\n🛑 تم إيقاف البوت يدوياً.")