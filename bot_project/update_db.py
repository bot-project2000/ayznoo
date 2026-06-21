from db_core import engine
from db_models import Base
import asyncio

async def update_database():
    async with engine.begin() as conn:
        # يقوم هذا الأمر بإنشاء أي جدول مفقود تلقائياً
        await conn.run_sync(Base.metadata.create_all)
    print("تم تحديث الجداول بنجاح!")

asyncio.run(update_database())