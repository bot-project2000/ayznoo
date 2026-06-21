from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
from sqlalchemy import text
from db_models import Base

# إعداد المسار لقاعدة البيانات
DATABASE_URL = "sqlite+aiosqlite:///bot_pro.db"

# إنشاء المحرك (Engine) الذي يدير الاتصالات
engine = create_async_engine(DATABASE_URL, echo=False)

# إنشاء "مصنع الجلسات" (SessionMaker)
AsyncSessionLocal = async_sessionmaker(engine, expire_on_commit=False)

# دالة لإنشاء الجداول
async def init_db():
    async with engine.begin() as conn:
        # إنشاء الجداول الموجودة في db_models
        await conn.run_sync(Base.metadata.create_all)
        
        # إنشاء جدول الإعدادات (password_settings) برمجياً مع إضافة الخدمات الجديدة
        await conn.execute(text("""
            CREATE TABLE IF NOT EXISTS password_settings (
                pass_type TEXT PRIMARY KEY,
                mode TEXT,
                password TEXT
            )
        """))
        
        # إضافة القيم الافتراضية للخدمات الأربعة لضمان عدم حدوث خطأ عند القراءة
        services = ['set_wifi', 'set_fb_2fa', 'set_fb_cookies', 'set_fb_mail']
        for service in services:
            await conn.execute(text(f"""
                INSERT OR IGNORE INTO password_settings (pass_type, mode, password) 
                VALUES ('{service}', 'random', 'default_pass')
            """))
        
        print("✅ تم بناء جميع الجداول بنجاح (مع تفعيل جميع خدمات الحفظ).")