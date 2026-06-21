import os
import sqlite3
import asyncio
from aiogram import Router, F, types
from aiogram.types import (
    Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton, 
    FSInputFile, ReplyKeyboardMarkup, KeyboardButton
)
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup

# استيرادات من ملفاتك الخاصة
from database import (
    get_users_with_balance_over_500, 
    process_withdrawal_completion, 
    DB_FILE, 
    get_setting, 
    save_setting, 
    get_user_db,
    check_permission
)
from config import ADMIN_ID

# --- الترتيب الصحيح: تعريف الروتر أولاً ---
admin_router = Router()

class AdminStates(StatesGroup):
    waiting_for_screen = State()
    waiting_for_2fa_emails = State()
    waiting_for_wif_emails = State()
    waiting_for_broadcast = State()
    waiting_for_apk = State()
    waiting_for_new_password = State()

# --- الآن المعالجات (Handlers) ستعمل لأن الروتر معرف بالفعل ---

# --- الدوال الخاصة بالكيبورد ---
def get_admin_tools_keyboard():
    buttons = [
        [KeyboardButton(text="إضافة إيميل WIF"), KeyboardButton(text="إضافة إيميل 2FA")],
        [KeyboardButton(text="إرسال إشعار للكل"), KeyboardButton(text="حالة الأزرار")],
        [KeyboardButton(text="فك حظر مستخدم"), KeyboardButton(text="حظر مستخدم")],
        [KeyboardButton(text="رفع شرح"), KeyboardButton(text="ضبط الباسوردات")],
        [KeyboardButton(text="إضافة إيميل"), KeyboardButton(text="إضافة بوت")],
        [KeyboardButton(text="فحص مستخدم"), KeyboardButton(text="رفع ملف APK")],
        [KeyboardButton(text="صلاحيات الأدمن")],
        [KeyboardButton(text="🔙 رجوع للرئيسية")]
    ]
    return ReplyKeyboardMarkup(keyboard=buttons, resize_keyboard=True, is_persistent=True)

# --- المعالجات ---
@admin_router.message(F.text == "صلاحيات الأدمن")
async def admin_permissions_menu(message: Message):
    await message.answer("🛠️ إدارة صلاحيات الأدمن:\nيمكنك إضافة أدمن جديد وتحديد صلاحياته (قريباً).")

@admin_router.message(F.text == "فحص مستخدم")
async def check_user_handler(message: Message, state: FSMContext):
    await message.answer("🔍 أرسلي ID المستخدم الذي تريدين فحصه:")

# --- المعالجات (Handlers) ---

@admin_router.message(F.text == "أدوات الأدمن")
async def admin_tools_menu(message: Message):
    if str(message.from_user.id) == str(ADMIN_ID):
        await message.answer("🛠️ مرحباً بك في أدوات الأدمن، اختر العملية المطلوبة:", reply_markup=get_admin_tools_keyboard())

@admin_router.message(F.text == "🔙 رجوع للرئيسية")
async def back_to_main(message: Message):
    from handlers import get_main_keyboard
    await message.answer("🏠 تم الرجوع للقائمة الرئيسية.", reply_markup=get_main_keyboard(message.from_user.id))

# --- الدوال الجديدة لإضافة الإيميلات ---

@admin_router.message(F.text == "إضافة إيميل 2FA")
async def start_add_2fa(message: Message, state: FSMContext):
    await state.set_state(AdminStates.waiting_for_2fa_emails)
    await message.answer("📥 ابعثي إيميلات الـ 2FA (يجب أن يكون التنسيق: Email|Pass|Cookies|ID):")

@admin_router.message(AdminStates.waiting_for_2fa_emails)
async def process_add_2fa(message: Message, state: FSMContext):
    lines = message.text.split('\n')
    valid_count = 0
    error_count = 0
    for line in lines:
        if not line.strip(): continue
        parts = line.strip().split('|')
        if len(parts) == 4:
            with open("accounts_2FA.txt", "a", encoding="utf-8") as f:
                f.write(line.strip() + "\n")
            valid_count += 1
        else:
            error_count += 1
    reply = f"✅ تم إضافة **{valid_count}** حساب بنجاح إلى ملف accounts_2FA.txt."
    if error_count > 0: reply += f"\n❌ تم تجاهل **{error_count}** سطر بسبب خطأ في التنسيق."
    await message.answer(reply)
    await state.clear()

@admin_router.message(F.text == "إضافة إيميل WIF")
async def start_add_wif(message: Message, state: FSMContext):
    await state.set_state(AdminStates.waiting_for_wif_emails)
    await message.answer("📥 ابعثي إيميلات الـ WIF (يجب أن يكون التنسيق: Email|Pass|Cookies|ID):")

@admin_router.message(AdminStates.waiting_for_wif_emails)
async def process_add_wif(message: Message, state: FSMContext):
    lines = message.text.split('\n')
    valid_count = 0
    error_count = 0
    for line in lines:
        if not line.strip(): continue
        parts = line.strip().split('|')
        if len(parts) == 4:
            with open("accounts_WIF.txt", "a", encoding="utf-8") as f:
                f.write(line.strip() + "\n")
            valid_count += 1
        else:
            error_count += 1
    reply = f"✅ تم إضافة **{valid_count}** حساب بنجاح إلى ملف accounts_WIF.txt."
    if error_count > 0: reply += f"\n❌ تم تجاهل **{error_count}** سطر بسبب خطأ في التنسيق."
    await message.answer(reply)
    await state.clear()

# --- العمليات الأساسية السابقة ---

@admin_router.message(F.text == "شيتات 72 ساعة")
async def show_dates(message: Message):
    aged_folder = "accounts/aged"
    if not os.path.exists(aged_folder):
        return await message.answer("⚠️ المجلد فارغ حالياً.")
    dates = sorted(os.listdir(aged_folder), reverse=True)
    keyboard = [[InlineKeyboardButton(text=f"📅 {date}", callback_data=f"date_{date}")] for date in dates]
    await message.answer("اختاري اليوم لعرض الشيتات الخاصة به:", reply_markup=InlineKeyboardMarkup(inline_keyboard=keyboard))

@admin_router.callback_query(F.data.startswith("date_"))
async def show_files_for_date(callback: CallbackQuery):
    date = callback.data.split("_")[1]
    folder_path = f"accounts/aged/{date}"
    files = [f for f in os.listdir(folder_path) if f.endswith(".txt")]
    for file in files:
        await callback.message.answer_document(document=FSInputFile(os.path.join(folder_path, file)), caption=f"📄 {file}")
    await callback.answer()

@admin_router.message(F.text == "طلبات السحب")
async def show_withdrawals(message: Message):
    users = get_users_with_balance_over_500()
    if not users:
        return await message.answer("✅ لا يوجد طلبات سحب حالياً.")
    for uid, balance, phone in users:
        text = f"👤 ID: {uid}\n💰 الرصيد: {balance} جنيه\n📱 كاش: {phone}"
        kb = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="إرسال سكرين وتصفير", callback_data=f"send_screen_{uid}")]])
        await message.answer(text, reply_markup=kb)

@admin_router.callback_query(F.data.startswith("send_screen_"))
async def prepare_screen_sending(callback: CallbackQuery, state: FSMContext):
    user_id = callback.data.split("_")[2]
    await state.update_data(target_user=user_id)
    await callback.message.answer("📸 أرسلي الآن صورة السكرين للإرسال:")
    await state.set_state(AdminStates.waiting_for_screen)

@admin_router.message(AdminStates.waiting_for_screen, F.photo)
async def send_screen_to_user(message: Message, state: FSMContext):
    data = await state.get_data()
    target_user = data.get("target_user")
    photo_id = message.photo[-1].file_id
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    cursor.execute("SELECT (balance_available + ref_balance_available), vodafone_number FROM users WHERE user_id = ?", (target_user,))
    user_row = cursor.fetchone()
    conn.close()
    balance = user_row[0] if user_row else 0
    phone = user_row[1] if user_row else "غير معروف"
    text = f"🎊 مبروك يا بطلة! رصيدك وصل! 🎊\n\nتم تحويل مبلغ **{balance}** جنيه إلى محفظة: {phone} بنجاح. ✅\n\n🔄 تم تصفير حسابك لتبدأي دورة ربح جديدة. بالتوفيق!"
    await message.bot.send_photo(chat_id=target_user, photo=photo_id, caption=text, parse_mode="Markdown")
    process_withdrawal_completion(target_user, "Admin", balance, phone)
    await message.answer("✅ تم إرسال السكرين وتصفير الرصيد للمستخدم.")
    await state.clear()
# --- معالجة الأزرار الجديدة للأدمن ---

# 1. إرسال إشعار للكل
@admin_router.message(F.text == "إرسال إشعار للكل")
async def start_broadcast_admin(message: Message, state: FSMContext):
    await state.set_state(AdminStates.waiting_for_broadcast)
    await message.answer("📢 اكتبي نص الإشعار الذي سيصل للجميع:")

# 2. رفع ملف APK
@admin_router.message(F.text == "رفع ملف APK")
async def start_apk_upload_admin(message: Message, state: FSMContext):
    await state.set_state(AdminStates.waiting_for_apk)
    await message.answer("📂 أرسلي ملف الـ APK الآن:")

# 3. حالة الأزرار (تغيير الحالة)
@admin_router.message(F.text == "حالة الأزرار")
async def toggle_buttons_menu(message: Message):
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="Cookies: تبديل", callback_data="toggle_fb_cookies")],
        [InlineKeyboardButton(text="2FA: تبديل", callback_data="toggle_fb_2fa")],
        [InlineKeyboardButton(text="2FA WIF: تبديل", callback_data="toggle_fb_2fa_wif")],
        [InlineKeyboardButton(text="Mail: تبديل", callback_data="toggle_fb_mail")]
    ])
    await message.answer("⚙️ اختاري الزر لتغيير حالته:", reply_markup=kb)

# 4. تغيير الباسوردات (مثال لباسورد ثابت)
@admin_router.message(F.text == "تغيير الباسوردات")
async def change_passwords_menu(message: Message):
    await message.answer("🔐 ميزة تغيير الباسوردات قيد التطوير، يمكنكِ تحديثها يدوياً في الكود حالياً.")

# كود تنفيذ الإرسال الحقيقي - معدل ليعمل مع الدالة التي تستخدم user_id=None
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton

@admin_router.message(AdminStates.waiting_for_broadcast)
async def execute_broadcast(message: Message, state: FSMContext):
    # تعريف الزر
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="✅ موافق", callback_data="delete_msg")]
    ])
    
    db_path = r"D:\cpa\bot_project\bot_pro.db"
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    cursor.execute("SELECT user_id FROM users")
    users = cursor.fetchall()
    conn.close()
    
    ADMIN_ID = 1317387414
    count = 0
    
    for user in users:
        uid = user[0]
        if int(uid) == ADMIN_ID: continue
        
        try:
            # التحقق: هل الرسالة تحتوي على صورة؟
            if message.photo:
                # إرسال الصورة مع الكابشن (الكلام) والزر
                await message.bot.send_photo(
                    chat_id=uid, 
                    photo=message.photo[-1].file_id, 
                    caption=message.caption or "", 
                    reply_markup=keyboard
                )
            else:
                # إرسال نص فقط مع الزر
                await message.bot.send_message(
                    chat_id=uid, 
                    text=message.text, 
                    reply_markup=keyboard
                )
            count += 1
        except Exception as e:
            print(f"❌ خطأ مع {uid}: {e}")
            
    await message.answer(f"✅ تم الإرسال بنجاح لـ {count} مستخدم.")
    await state.clear()
from database import set_password_config

@admin_router.message(F.text == "ضبط الباسوردات")
async def settings_menu(message: Message):
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="باسورد كوكيز فيسبوك", callback_data="set_fb_cookies")],
        [InlineKeyboardButton(text="باسورد فيسبوك إيميل", callback_data="set_fb_mail")],
        [InlineKeyboardButton(text="باسورد فيسبوك 2FA", callback_data="set_fb_2fa")],
        [InlineKeyboardButton(text="باسورد فيسبوك WIF", callback_data="set_fb_wif")]
    ])
    await message.answer("اختر النظام لضبط الباسورد الخاص به:", reply_markup=keyboard)

@admin_router.callback_query(lambda c: c.data.startswith("set_"))
async def process_password_type(callback: CallbackQuery, state: FSMContext):
    await state.update_data(target_type=callback.data)
    await state.set_state(AdminStates.waiting_for_new_password)
    await callback.message.answer("أرسلي الباسورد الثابت، أو اكتبي 'random' ليكون عشوائياً:")

@admin_router.message(AdminStates.waiting_for_new_password)
async def save_password(message: Message, state: FSMContext):
    data = await state.get_data()
    pass_type = data.get("target_type") # مثلاً: set_fb_mail
    val = message.text.strip() # استخدام strip للتخلص من أي مسافات زائدة
    
    # القوة الضاربة: نفتح القاعدة ونكتب فيها مباشرة لضمان الحفظ
    import sqlite3
    db_path = r"D:\cpa\bot_project\bot_pro.db"
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    try:
        # حذف أي سجل قديم بنفس النوع لضمان التحديث
        cursor.execute("DELETE FROM password_settings WHERE pass_type = ?", (pass_type,))
        
        # إضافة السجل الجديد
        if val.lower() == 'random':
            cursor.execute("INSERT INTO password_settings (pass_type, mode, password) VALUES (?, ?, ?)", (pass_type, 'random', 'random'))
            await message.answer(f"✅ تم ضبط {pass_type} ليكون عشوائياً في القاعدة.")
        else:
            cursor.execute("INSERT INTO password_settings (pass_type, mode, password) VALUES (?, ?, ?)", (pass_type, 'custom', val))
            await message.answer(f"✅ تم تثبيت الباسورد لـ {pass_type}: {val} في القاعدة.")
        
        # حفظ التغييرات وإغلاق الاتصال
        conn.commit()
    except Exception as e:
        await message.answer(f"❌ حدث خطأ أثناء الحفظ: {e}")
    finally:
        conn.close()
        await state.clear()
# دالة للتأكد من الصلاحية قبل تنفيذ أي أمر
def admin_only(action):
    def decorator(func):
        async def wrapper(message: Message, *args, **kwargs):
            if str(message.from_user.id) == str(ADMIN_ID) or check_permission(message.from_user.id, action):
                return await func(message, *args, **kwargs)
            else:
                await message.answer("🚫 ليس لديك صلاحية للقيام بهذا الإجراء.")
        return wrapper
    return decorator

# مثال على استخدامها في أمر حظر مستخدم:
@admin_router.message(F.text == "حظر مستخدم")
@admin_only("ban")
async def ban_user_handler(message: Message):
    await message.answer("أرسلي ID المستخدم للحظر:")  

from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton, CallbackQuery

from aiogram.types import FSInputFile

@admin_router.message(F.text.in_({"إحصائيات الحسابات كاملة", "/admin_stats"}))
async def admin_dashboard(message: types.Message):
    if message.from_user.id != 1317387414: 
        return
    
    try:
        from database import get_accounts_count
        c2fa, cwif = get_accounts_count()
        
        conn = sqlite3.connect(r"D:\cpa\bot_project\bot_pro.db")
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM processed_accounts WHERE status='success'")
        total_s = cursor.fetchone()[0]
        cursor.execute("SELECT COUNT(*) FROM processed_accounts WHERE status='failed'")
        total_f = cursor.fetchone()[0]
        conn.close()

        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="24 ساعة", callback_data="stats_24"),
             InlineKeyboardButton(text="48 ساعة", callback_data="stats_48")],
            [InlineKeyboardButton(text="72 ساعة", callback_data="stats_72"),
             InlineKeyboardButton(text="📊 تصدير كامل", callback_data="export_stats")]
        ])

        text = (
            "🔐 **لوحة تحكم الأدمن الشاملة**\n\n"
            f"📦 **المخزون الحالي:**\n"
            f"• 2FA: `{c2fa}` | WIF: `{cwif}`\n\n"
            f"📈 **إجمالي الأداء:**\n"
            f"✅ ناجح: `{total_s}` | ❌ فاشل: `{total_f}`\n\n"
            "اختاري الفترة الزمنية لعرض تفاصيل أدق:"
        )
        await message.answer(text, reply_markup=keyboard, parse_mode="Markdown")
        
    except Exception as e:
        await message.answer(f"⚠️ خطأ أثناء تحميل اللوحة: {e}")