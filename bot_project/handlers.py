print("--- تم تحميل ملف handlers.py بنسخة كاملة ---")
import asyncio, sqlite3, random, secrets, string, pyotp
from aiogram import Router, F
from aiogram.filters import CommandStart, StateFilter
from aiogram.types import Message, ReplyKeyboardMarkup, KeyboardButton, ReplyKeyboardRemove, InlineKeyboardMarkup, InlineKeyboardButton, CallbackQuery
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from config import ADMIN_ID, DB_FILE
from database import get_setting, update_success_db, process_check_result
from utils import generate_random_name, generate_random_password
from fb_2fa_logic import check_fb_2fa_cookies

router = Router()



# --- تعريف الحالات ---
class FacebookCookiesProcess(StatesGroup):
    waiting_for_email_or_phone = State()

class BotStates(StatesGroup):
    waiting_for_api_id = State()


# --- الدالة العامة للتصحيح ---




# 4. ثم ضعي باقي الدوال الخاصة بك بالترتيب

def get_main_keyboard(user_id):
    # تعريف الزر الجديد
    gmail_btn = [KeyboardButton(text="📥 إنشاء Gmail جديد")]
    
    # تعريف الأزرار بناءً على الصلاحيات
    if str(user_id) == str(ADMIN_ID):
        buttons = [
            [KeyboardButton(text="Facebook 2FA"), KeyboardButton(text="Facebook 2FA WIF")],
            [KeyboardButton(text="Facebook Cookies"), KeyboardButton(text="Facebook Mail")],
            gmail_btn,
            [KeyboardButton(text="أدوات الأدمن")], 
            [KeyboardButton(text="طلبات السحب")],
            [KeyboardButton(text="شيتات 24 ساعة")],
            [KeyboardButton(text="إحصائيات الحسابات كاملة")]
        ]
    else:
        buttons = [
            [KeyboardButton(text="Facebook 2FA"), KeyboardButton(text="Facebook 2FA WIF")],
            [KeyboardButton(text="Facebook Cookies"), KeyboardButton(text="Facebook Mail")],
            gmail_btn,
            [KeyboardButton(text="تنزيل التطبيق (APK)")],
            [KeyboardButton(text="رصيدي"), KeyboardButton(text="إحالاتي"), KeyboardButton(text="وضعي")],
            [KeyboardButton(text="شرح الشغل"), KeyboardButton(text="خدمات البوتات"), KeyboardButton(text="عناوين الإيميلات")],
            [KeyboardButton(text="مساعدة"), KeyboardButton(text="الـ ID بتاعي")]
        ]
    
    # نستخدم resize_keyboard=True لجعل الأزرار مناسبة للشاشة
    return ReplyKeyboardMarkup(keyboard=buttons, resize_keyboard=True)
# إضافة دالة السحب من الملفات لتكون متاحة لجميع الأزرار
def get_and_remove_account(file_name):
    if not os.path.exists(file_name):
        return None
    with open(file_name, 'r', encoding='utf-8') as f:
        lines = f.readlines()
    if not lines:
        return None
    account = lines[0].strip()
    with open(file_name, 'w', encoding='utf-8') as f:
        f.writelines(lines[1:])
    return account

# استيراد الدوال القديمة
from database import (get_stats_last_24h, add_bot, get_bots, delete_bot, 
                      add_email, get_emails, delete_email, add_tutorial, get_tutorials, 
                      delete_tutorial_db, log_cookie_success, update_success_db, save_cookie_to_file, 
                      save_2fa_mail_to_file, log_operation, update_user_vodafone, get_setting, save_setting,
                      can_request_account, is_user_banned)

# استيراد الدوال المطلوبة للأزرار (بدون states)
from utils import generate_random_name, generate_random_password

# تعريف الـ Router الأساسي
router = Router()

# --- دالة جلب بيانات المستخدم الجديدة (احترافية وسريعة) ---
async def get_user_data(user_id: int):
    async with AsyncSessionLocal() as session:
        result = await session.execute(select(User).where(User.user_id == user_id))
        user = result.scalar_one_or_none()
        return user

# --- كود زر Facebook Cookies المحدث ---
@router.message(F.text == "Facebook Cookies")
async def handle_fb_cookies(message: Message, state: FSMContext):
    # الحارس: قراءة الحالة من النظام الجديد باستخدام await
    val = await get_setting("status_fb_cookies", "True")
    print(f"DEBUG: البوت داخل دالة الكوكيز - القيمة المقروءة: {val}")
    
    if str(val).strip().lower() == "false":
        return await message.answer("⚠️ خدمة Facebook Cookies متوقفة حالياً للصيانة.")
    
    # التنظيف الجذري: يقتل أي عملية أو طلب سابق
    await state.clear() 
    
    # فحص الحظر
    if is_user_banned(message.from_user.id):
        return await message.answer("🚫 أنت محظور من استخدام البوت.")
        
    # بدء الدورة
    await message.answer("🍪 جاري جلب بيانات فيسبوك كوكيز (نظام معزول)...")
    
    # توليد البيانات
    name = generate_random_name()
    password = generate_random_password()
    await state.update_data(gen_name=name, gen_pass=password)
    
    await message.answer(
        f"👤 **بيانات الحساب المقترحة:**\n\nالاسم: `{name}`\nالباسورد: `{password}`\n\n👈 أرسلي البريد الإلكتروني أو رقم الهاتف:", 
        parse_mode="Markdown", reply_markup=get_cancel_keyboard()
    )
    
    # الدخول في حالة الكوكيز
    await state.set_state(FacebookCookiesProcess.waiting_for_email_or_phone)
    await message.answer("✅ تم اختيار فحص الكوكيز. أرسلي البيانات الآن:")

@router.message(F.text == "Facebook 2FA WIF")
async def handle_wif_button(message: Message, state: FSMContext):
    # فحص الحظر والصلاحية (اختياري، كما كان لديكِ)
    if await is_user_banned(message.from_user.id):
        return await message.answer("🚫 أنت محظور.")
    
    # تصحيح الاستيراد: حذف .py من نهاية اسم الملف
    from fb_wif_2fa_router import start_fb_wif 
    
    # تنفيذ الدالة
    await start_fb_wif(message, state)
    
    # استدعاء المنطق
    from fb_wif_logic import start_fb_wif
    await start_fb_wif(message, state)

# --- بقية الدوال (Handlers) الخاصة بك تأتي هنا ---
# --- استيراد الدوال من قاعدة البيانات ---
# في ملف handlers.py
from database import (
    get_user_db, log_operation, is_user_banned, can_request_account, 
    cancel_current_work, process_check_result, update_success_db, 
    is_duplicate, add_to_processed, check_and_ban_user, update_user_vodafone,
    get_tutorials, delete_tutorial_db, add_bot, get_bots, delete_bot, 
    add_email, get_emails, delete_email, add_tutorial, get_admin_stats, get_file_counts
)

# --- تعريف الـ Router الخاص بالهاندلرز ---
router = Router()

ADMIN_ID = "1317387414"
SUPPORT_LINK = "https://t.me/your_username"

SUCCESS_MESSAGES = [
    "🌟 عمل رائع! استمري في هذا الأداء المذهل.", 
    "🚀 برافو! الحساب تم التحقق منه بنجاح.", 
    "💎 أنتِ محترفة! الحساب أصبح جاهزاً.", 
    "🔥 استمري، فالقمة بانتظارك!", 
    "🎯 هدف جديد تم تحقيقه! الحساب جاهز للعمل."
]

def generate_random_name():
    first_names = ["James", "Emma", "Robert", "Olivia", "William", "Sophia", "Michael", "Isabella", "David", "Charlotte"]
    last_names = ["Miller", "Davis", "Wilson", "Taylor", "Anderson", "Thomas", "Moore", "Martin", "Jackson", "White"]
    return f"{random.choice(first_names)} {random.choice(last_names)}"

def generate_random_password():
    return ''.join(secrets.choice(string.ascii_letters + string.digits + "!@#$%") for _ in range(12))

class AddAccounts(StatesGroup): waiting_for_accounts = State()
class AdminUpload(StatesGroup): waiting_for_media = State(); waiting_for_details = State()
class AdminAdd(StatesGroup): add_bot_name = State(); add_bot_link = State(); add_email_title = State(); add_email_content = State()
class FacebookCookiesProcess(StatesGroup): waiting_for_email_or_phone = State(); waiting_for_id = State(); waiting_for_cookies = State()
class FacebookMail2FAProcess(StatesGroup): waiting_for_email = State(); waiting_for_2fa_key = State(); waiting_for_id = State(); waiting_for_cookies = State()
class EditWallet(StatesGroup): waiting_for_number = State()

def get_cancel_keyboard(): return ReplyKeyboardMarkup(keyboard=[[KeyboardButton(text="إلغاء")]], resize_keyboard=True)

async def send_success_message(message: Message):
    telegram_name = message.from_user.first_name
    msg = random.choice(SUCCESS_MESSAGES)
    await message.answer(f"🌟 **تهانينا يا {telegram_name}!** 🌟\n\n{msg}", parse_mode="Markdown")


 
 
    
    # استخدام المحرك الجديد لتسجيل المستخدم
    async with AsyncSessionLocal() as session:
        # فحص هل المستخدم موجود أصلاً في القاعدة الجديدة
        result = await session.execute(select(User).where(User.user_id == user_id))
        user = result.scalar_one_or_none()
        
        if not user:
            # إذا لم يكن موجوداً، نقوم بإضافته
            new_user = User(user_id=user_id)
            session.add(new_user)
            await session.commit()
            print(f"✅ تم تسجيل المستخدم {user_id} في القاعدة الجديدة بنجاح.")
    
    # جلب البيانات لعرضها في رسالة الترحيب
    u_data = await get_user_data(user_id)
    
    if u_data and u_data.banned:
        kb = InlineKeyboardMarkup(inline_keyboard=[[
            InlineKeyboardButton(text="📞 الاتصال بالدعم الفني", url=SUPPORT_LINK)
        ]])
        return await message.answer("🚫 حسابك متوقف مؤقتاً. يرجى الاتصال بالدعم الفني.", reply_markup=kb)
    

# تأكدي أن F مستوردة من aiogram
from aiogram.types import ReplyKeyboardRemove # تأكدي من هذا الاستيراد

@router.message(F.text.in_({"إلغاء", "إلغاء العملية", "رجوع", "🔙 رجوع للرئيسية"}))
async def cancel_process(message: Message, state: FSMContext):
    await state.clear()
    
    try:
        await cancel_current_work(message.from_user.id, message.bot)
    except Exception as e:
        print(f"Error in cancel_current_work: {e}")
        
    # --- التعديل هنا: إزالة الكيبورد القديم تماماً أولاً ---
    await message.answer("جاري التحديث...", reply_markup=ReplyKeyboardRemove())
    
    
@router.message(F.text == "وضعي")
async def check_my_status(message: Message):
    # استخدام الدالة الجديدة بدلاً من القديمة
    user = await get_user_data(message.from_user.id)
    
    if user and user.banned:
        await message.answer("🚫 حسابك محظور حالياً من استخدام خدمات البوت. يرجى التواصل مع الدعم الفني.")
    else:
        await message.answer("✅ حسابك سليم ومسموح لكِ باستخدام جميع خدمات البوت. استمري في الإبداع! 🚀")
@router.message(F.text == "رصيدي")
async def show_balance(message: Message, state: FSMContext):
    # جلب البيانات باستخدام المحرك الجديد
    user = await get_user_data(message.from_user.id)
    
    if not user:
        await message.answer("⚠️ لم يتم العثور على بياناتك في النظام، يرجى الضغط على /start")
        return

    # حساب الأرصدة (باستخدام البيانات الجديدة)
    total_balance = (user.balance_available + user.ref_balance_available)
    pending = user.balance_pending
    ref_balance = user.ref_balance_available
    available_for_withdraw = user.balance_available
    vodafone = user.vodafone_number if user.vodafone_number else "غير محدد"
    
    text = (f"💰 **حسابك والأرباح**\n\n"
            f"📊 إجمالي الرصيد: `{total_balance}` جنيه\n"
            f"⏳ رصيد معلق: `{pending}` جنيه\n"
            f"👥 رصيد إحالات متاح: `{ref_balance}` جنيه\n\n"
            f"💵 **الرصيد القابل للسحب:** `{available_for_withdraw + ref_balance}` جنيه\n"
            f"📱 رقم فودافون كاش: `{vodafone}`\n\n"
            f"✨ استمري يا بطلة، كل خطوة بتقربك للقمة! 🚀")
            
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="💵 طلب سحب", callback_data="withdraw")],
        [InlineKeyboardButton(text="تعديل رقم الكاش", callback_data="edit_wallet")]
    ])
    await message.answer(text, reply_markup=kb, parse_mode="Markdown")

@router.message(EditWallet.waiting_for_number)
async def save_wallet(message: Message, state: FSMContext):
    new_number = message.text.strip()
    update_user_vodafone(message.from_user.id, new_number) 
    await message.answer(f"✅ تم تحديث رقم الكاش إلى: `{new_number}`", parse_mode="Markdown")
    await state.clear()


@router.message(F.text == "إحالاتي")
async def show_referrals(message: Message):
    try:
        user_id = str(message.from_user.id)
        
        # الاتصال بقاعدة البيانات باستخدام النظام الحديث
        async with AsyncSessionLocal() as session:
            # استعلام لجلب عدد الإحالات
            query = text("SELECT COUNT(*) FROM referrals WHERE referrer_id = :uid")
            result = await session.execute(query, {"uid": user_id})
            count = result.scalar()
        
        # جلب اسم المستخدم للبوت وتوليد الرابط
        bot_info = await message.bot.get_me()
        bot_username = bot_info.username
        ref_link = f"https://t.me/{bot_username}?start={user_id}"
        
        # الرسالة التحفيزية
        text_message = (f"👥 **لوحة التحكم في الإحالات (نشاطك المستمر)**\n\n"
                        f"📊 عدد الأبطال الذين انضموا لعالمك: `{count}` شخص\n"
                        f"🔗 رابطك السري للنمو:\n`{ref_link}`\n\n"
                        f"🚀 **رسالة القيادة:**\n"
                        f"بصي يا بطلة.. الـ 10% اللي بتجيلك مش مجرد فلوس، دي 'عائد ذكاء'. كل شخص بيسجل من خلالك هو حجر أساس في إمبراطوريتك الخاصة. "
                        f"في عالم الأعمال، اللي بيبدأ صغير بيوصل كبير، وأنتِ بذكائك وتعبك النهاردة بتأسسي أرقام مش هتشوفيها غير في أحلام غيرك.\n\n"
                        f"المستقبل مش مستني حد، المستقبَل بتصنعيه بإيديكِ وبالرابط ده. كل شير بتعمليه هو خطوة أقرب للحرية المالية. "
                        f"خدي نفس عميق، ووريهم قوتك.. إحنا هنا بنبني قصص نجاح، ومش هنقبل بأقل من القمة! 👑💎")
        
        await message.answer(text_message, parse_mode="Markdown")
        
    except Exception as e:
        await message.answer(f"⚠️ حدث خطأ أثناء جلب البيانات: {str(e)}")


    
print("--- تم تحميل ملف handlers.py بنجاح ---")
import os, asyncio, sqlite3, random, secrets, string, pyotp
from aiogram import Router, F
from aiogram.filters import CommandStart
from aiogram.types import Message, ReplyKeyboardMarkup, KeyboardButton, ReplyKeyboardRemove
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from config import ADMIN_ID, DB_FILE
from db_models import User
from db_core import AsyncSessionLocal
from sqlalchemy import select

# استيراد الدوال من ملفاتك (تأكدي أن الملفات موجودة في نفس المجلد)
from database import get_setting, save_setting, can_request_account, get_user_db
from utils import generate_random_name, generate_random_password

router = Router()

# --- تعريف الحالات الخاصة بـ Facebook Mail ---
class FacebookMail2FAProcess(StatesGroup):
    waiting_for_email = State()
    waiting_for_2fa_key = State()
    waiting_for_id = State()
    waiting_for_cookies = State()

def get_cancel_keyboard(): 
    return ReplyKeyboardMarkup(keyboard=[[KeyboardButton(text="إلغاء")]], resize_keyboard=True)

# --- دالة البداية (Facebook Mail) ---
@router.message(F.text == "Facebook Mail")
async def start_fb_mail_2fa(message: Message, state: FSMContext):
    # فحص حالة الخدمة
    if get_setting("status_fb_mail", "True") == "False":
        return await message.answer("⚠️ خدمة Facebook Mail متوقفة حالياً للصيانة.", reply_markup=message.reply_markup)
    
    await state.clear()
    name = generate_random_name()
    password = generate_random_password()
    await state.update_data(gen_name=name, gen_pass=password)
    
    msg = (f"👤 **بيانات الحساب المقترحة (للنسخ):**\n\nالاسم: `{name}`\nالباسورد: `{password}`\n\n--- أرسل البريد الإلكتروني الآن:")
    await message.answer(msg, parse_mode="Markdown", reply_markup=get_cancel_keyboard())
    await state.set_state(FacebookMail2FAProcess.waiting_for_email)

# --- تسلسل الخطوات (تم دمجها هنا) ---
@router.message(FacebookMail2FAProcess.waiting_for_email)
async def get_mail_email(message: Message, state: FSMContext):
    await state.update_data(contact=message.text)
    await message.answer("🔑 أرسل مفتاح الـ 2FA:")
    await state.set_state(FacebookMail2FAProcess.waiting_for_2fa_key)

@router.message(FacebookMail2FAProcess.waiting_for_2fa_key)
async def get_mail_2fa(message: Message, state: FSMContext):
    try:
        code = pyotp.TOTP(message.text.replace(" ", "")).now()
        await state.update_data(key_2fa=message.text)
        await message.answer(f"✅ كود الـ 2FA: `{code}`\n\n🆔 أرسل الـ ID:", parse_mode="Markdown")
        await state.set_state(FacebookMail2FAProcess.waiting_for_id)
    except: 
        await message.answer("❌ مفتاح خطأ، حاول مجدداً:")

@router.message(FacebookMail2FAProcess.waiting_for_id)
async def get_mail_id(message: Message, state: FSMContext):
    await state.update_data(acc_id=message.text)
    await message.answer("🍪 أرسل الكوكيز للبدء في التشيك:")
    await state.set_state(FacebookMail2FAProcess.waiting_for_cookies)

@router.message(FacebookMail2FAProcess.waiting_for_cookies)
async def finish_mail_2fa(message: Message, state: FSMContext):
    user_data = await state.get_data()
    cookies_text = message.text.strip()
    wait = await message.answer("⏳ جاري التحقق والتشييك...")
    try:
        is_valid, msg = await check_fb_2fa_cookies(
            cookies_text, user_data['key_2fa'], user_data['gen_name'], 
            message.from_user.first_name, str(message.from_user.id), 
            user_data['contact'], user_data['acc_id'], user_data['gen_pass']
        )
        await process_check_result(str(message.from_user.id), is_valid, message.bot)
        await wait.delete()
        if is_valid:
            update_success_db(str(message.from_user.id))
            await send_success_message(message)
            await message.answer(msg, reply_markup=get_main_keyboard(message.from_user.id))
        else: 
            await message.answer(f"❌ فشل: {msg}")
    except Exception as e:
        if wait: await wait.delete()
        await message.answer(f"⚠️ خطأ تقني أثناء التشييك: {str(e)}")
    await state.clear()

# --- إلغاء العمليات ---
@router.message(F.text == "إلغاء")
async def cancel(message: Message, state: FSMContext):
    await state.clear()
    await message.answer("تم إلغاء العملية.", reply_markup=ReplyKeyboardRemove())

@router.message(F.text == "Facebook 2FA")
async def start_fb_2fa_handler(message: Message, state: FSMContext):
    # --- الحارس (شرط إيقاف الخدمة) ---
    if get_setting("status_fb_2fa", "True") == "False":
        return await message.answer(
            "⚠️ خدمة Facebook 2FA متوقفة حالياً للصيانة.", 
            reply_markup=message.reply_markup
        )
    # --------------------------------
    
    # --- إضافة الكنترول ---
    allowed, reason = await can_request_account(message.from_user.id)
    if not allowed:
        return await message.answer(reason)
    # ---------------------
    
    from fb_2fa_logic import start_fb_2fa
    await start_fb_2fa(message, state)

@router.message(FacebookMail2FAProcess.waiting_for_email)
async def get_mail_email(message: Message, state: FSMContext):
    await state.update_data(contact=message.text)
    await message.answer("🔑 أرسل مفتاح الـ 2FA:")
    await state.set_state(FacebookMail2FAProcess.waiting_for_2fa_key)

@router.message(FacebookMail2FAProcess.waiting_for_2fa_key)
async def get_mail_2fa(message: Message, state: FSMContext):
    try:
        code = pyotp.TOTP(message.text.replace(" ", "")).now()
        await state.update_data(key_2fa=message.text)
        await message.answer(f"✅ كود الـ 2FA: `{code}`\n\n🆔 أرسل الـ ID:", parse_mode="Markdown")
        await state.set_state(FacebookMail2FAProcess.waiting_for_id)
    except: await message.answer("❌ مفتاح خطأ.")

@router.message(FacebookMail2FAProcess.waiting_for_id)
async def get_mail_id(message: Message, state: FSMContext):
    await state.update_data(acc_id=message.text)
    await message.answer("🍪 أرسل الكوكيز للبدء في التشيك:")
    await state.set_state(FacebookMail2FAProcess.waiting_for_cookies)

from database import update_success_db, is_duplicate, add_to_processed # تأكدي من استيراد الدوال

@router.message(FacebookMail2FAProcess.waiting_for_cookies)
async def finish_mail_2fa(message: Message, state: FSMContext):
    user_data = await state.get_data()
    cookies_text = message.text.strip()
    acc_id = user_data.get('acc_id')
    user_id = str(message.from_user.id)

    # 1. فحص التكرار قبل البدء (منع التكرار)
    if is_duplicate(acc_id):
        await message.answer("⛔ هذا الحساب تم فحصه مسبقاً في النظام ولا يمكن استخدامه مجدداً!")
        await state.clear()
        return

    wait = await message.answer("⏳ جاري التحقق والتشييك الحقيقي...")
    try:
        is_valid, msg = await check_fb_2fa_cookies(cookies_text, user_data['key_2fa'], user_data['gen_name'], 
                                                   message.from_user.first_name, user_id, 
                                                   user_data['contact'], acc_id, user_data['gen_pass'])
        await wait.delete()
        
        if is_valid:
            # 2. إضافة الحساب للقائمة المعالجة عند النجاح فقط
            add_to_processed(acc_id, user_id)
            
            update_success_db(user_id)
            await send_success_message(message)
            await message.answer(msg, reply_markup=get_main_keyboard(message.from_user.id))
        else: 
            await message.answer(f"❌ {msg}")
            
    except Exception as e:
        if wait: await wait.delete()
        await message.answer(f"⚠️ خطأ تقني أثناء التشييك: {str(e)}")
    
    await state.clear()

@router.message(F.text == "Facebook Mail")
async def start_fb_mail_2fa(message: Message, state: FSMContext):
    await state.clear()
    name = generate_random_name()
    password = generate_random_password()
    await state.update_data(gen_name=name, gen_pass=password)
    msg = (f"👤 **بيانات الحساب المقترحة (للنسخ):**\n\nالاسم: `{name}`\nالباسورد: `{password}`\n\n--- أرسل البريد الإلكتروني الآن:")
    await message.answer(msg, parse_mode="Markdown", reply_markup=get_cancel_keyboard())
    await state.set_state(FacebookMail2FAProcess.waiting_for_email)

@router.message(F.text == "Facebook 2FA")
async def test_fb_2fa(message: Message, state: FSMContext):
    # طباعة رسالة في الشاشة السوداء للتأكد أن الزر يعمل
    print(f"DEBUG: المستخدم {message.from_user.id} ضغط على زر 2FA")
    
    # محاولة فحص حالة قاعدة البيانات
    try:
        user_id = message.from_user.id
        allowed, reason = await can_request_account(user_id)
        print(f"DEBUG: حالة المستخدم هي {allowed}, والسبب هو {reason}")
        
        if not allowed:
            await message.answer(f"🚫 تم رفض الطلب: {reason}")
            return
            
        from fb_2fa_logic import start_fb_2fa
        await start_fb_2fa(message, state)
        
    except Exception as e:
        print(f"DEBUG: حدث خطأ في الدالة: {e}")
        await message.answer("حدث خطأ تقني، راجعي الـ Terminal.")

    # 1. قراءة الملف بحرية (يعد أي سطر يحتوي على @ كإيميل)
    try:
        with open("accounts.txt", "r", encoding="utf-8") as f:
            lines = f.readlines()
            # يحسب أي إيميل يحتوي على @
            total_mails = len([line for line in lines if "@" in line])
    except:
        total_mails = 0

    # 2. فحص قاعدة البيانات
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    
    # جلب إجمالي السجلات
    cursor.execute("SELECT COUNT(*) FROM logs")
    total_logs = cursor.fetchone()[0]
    
    # جلب تفاصيل العمليات (الأنواع الموجودة فعلياً)
    cursor.execute("SELECT type, COUNT(*) FROM logs GROUP BY type")
    db_types = cursor.fetchall()
    
    conn.close()
    
    # تنسيق النتائج
    await message.answer(
        f"📊 **تقرير الإحصائيات الدقيق:**\n\n"
        f"📂 إجمالي الحسابات في الملف: {total_mails}\n"
        f"🗄️ إجمالي العمليات في القاعدة: {total_logs}\n\n"
        f"⚙️ تفاصيل القاعدة:\n{db_types}\n\n"
        f"💡 ملاحظة: إذا كانت الأنواع في القاعدة فارغة []، فهذا يعني أن ملفات الـ logic لا ترسل البيانات!"
    )

@router.message(F.text == "إضافة حسابات هوتميل")
async def start_add_accounts(message: Message, state: FSMContext):
    if str(message.from_user.id) != str(ADMIN_ID): return await message.answer("❌ مخصص للأدمن فقط.")
    await message.answer("📥 أرسل الإيميلات بالشكل التالي:\n`email|password|token|client_id`", parse_mode="Markdown")
    await state.set_state(AddAccounts.waiting_for_accounts)

@router.message(AddAccounts.waiting_for_accounts)
async def save_accounts(message: Message, state: FSMContext):
    lines = message.text.strip().split('\n')
    added_count = 0
    with open("accounts.txt", "a", encoding="utf-8") as f:
        for line in lines:
            if len(line.split('|')) == 4:
                f.write(line + "\n")
                added_count += 1
            else: await message.answer(f"⚠️ خطأ في السطر: {line[:20]}...")
    await message.answer(f"🎉 تم إضافة {added_count} حساب.", parse_mode="Markdown")
    await state.clear()

@router.message(F.text == "رفع شرح")
async def start_upload(message: Message, state: FSMContext):
    if str(message.from_user.id) != str(ADMIN_ID): return
    await message.answer("📥 أرسل الفيديو أو الصورة:")
    await state.set_state(AdminUpload.waiting_for_media)

@router.message(AdminUpload.waiting_for_media, F.video | F.photo)
async def get_media(message: Message, state: FSMContext):
    m_id = message.video.file_id if message.video else message.photo[-1].file_id
    await state.update_data(media_id=m_id, media_type="video" if message.video else "photo")
    await message.answer("📝 أرسل العنوان:")
    await state.set_state(AdminUpload.waiting_for_details)

@router.message(AdminUpload.waiting_for_details)
async def save_upload(message: Message, state: FSMContext):
    data = await state.get_data()
    add_tutorial(message.text, data['media_id'], data['media_type'])
    await message.answer(f"✅ تم حفظ الشرح: {message.text}")
    await state.clear()

@router.message(F.text == "شرح الشغل")
async def show_tutorials_menu(message: Message):
    tutorials = get_tutorials()
    if not tutorials: return await message.answer("⚠️ لا توجد شروحات.")
    keyboard = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text=t[1], callback_data=f"show_{t[0]}")] for t in tutorials])
    await message.answer("📚 اختر الشرح:", reply_markup=keyboard)

@router.callback_query(F.data.startswith("show_"))
async def play_tutorial(callback: CallbackQuery):
    t_id = int(callback.data.split('_')[1])
    t = next((x for x in get_tutorials() if x[0] == t_id), None)
    if not t: return await callback.answer("⚠️ غير موجود.")
    kb = InlineKeyboardMarkup(inline_keyboard=[])
    if str(callback.from_user.id) == str(ADMIN_ID):
        kb.inline_keyboard.append([InlineKeyboardButton(text="🗑️ حذف الشرح", callback_data=f"del_{t_id}")])
    if t[3] == "video": await callback.message.answer_video(t[2], caption=t[1], reply_markup=kb)
    else: await callback.message.answer_photo(t[2], caption=t[1], reply_markup=kb)
    await callback.answer()

@router.callback_query(F.data.startswith("del_"))
async def delete_tutorial(callback: CallbackQuery):
    delete_tutorial_db(int(callback.data.split('_')[1]))
    await callback.message.edit_text("✅ تم الحذف.")

@router.message(F.text == "إضافة بوت")
async def start_add_bot(message: Message, state: FSMContext):
    if str(message.from_user.id) != str(ADMIN_ID): return
    await message.answer("🤖 أرسل اسم البوت:")
    await state.set_state(AdminAdd.add_bot_name)

@router.message(AdminAdd.add_bot_name)
async def get_bot_name(message: Message, state: FSMContext):
    await state.update_data(b_name=message.text)
    await message.answer("🔗 أرسل الرابط:")
    await state.set_state(AdminAdd.add_bot_link)

@router.message(AdminAdd.add_bot_link)
async def get_bot_link(message: Message, state: FSMContext):
    data = await state.get_data()
    add_bot(data['b_name'], message.text)
    await message.answer("✅ تم.")
    await state.clear()

@router.message(F.text == "خدمات البوتات")
async def show_bots(message: Message):
    bots = get_bots()
    if not bots: return await message.answer("⚠️ لا توجد.")
    keyboard = InlineKeyboardMarkup(inline_keyboard=[])
    for b_id, name, link in bots:
        if str(message.from_user.id) == str(ADMIN_ID):
            keyboard.inline_keyboard.append([InlineKeyboardButton(text=f"🗑️ حذف {name}", callback_data=f"delbot_{b_id}")])
    await message.answer("🤖 القائمة:", reply_markup=keyboard)

@router.callback_query(F.data.startswith("delbot_"))
async def delete_bot_cb(callback: CallbackQuery):
    delete_bot(int(callback.data.split('_')[1]))
    await callback.message.edit_text("✅ تم الحذف.")

@router.message(F.text == "إضافة إيميل")
async def start_add_email(message: Message, state: FSMContext):
    if str(message.from_user.id) != str(ADMIN_ID): return
    await message.answer("📌 أرسل عنوان الإيميل:")
    await state.set_state(AdminAdd.add_email_title)

@router.message(AdminAdd.add_email_title)
async def get_email_title(message: Message, state: FSMContext):
    await state.update_data(e_title=message.text)
    await message.answer("📧 أرسل المحتوى:")
    await state.set_state(AdminAdd.add_email_content)

@router.message(AdminAdd.add_email_content)
async def get_email_content(message: Message, state: FSMContext):
    data = await state.get_data()
    add_email(data['e_title'], message.text)
    await message.answer("✅ تم.")
    await state.clear()

@router.message(F.text == "عناوين الإيميلات")
async def show_emails(message: Message):
    emails = get_emails()
    if not emails: return await message.answer("⚠️ لا توجد.")
    keyboard = InlineKeyboardMarkup(inline_keyboard=[])
    for e_id, title, content in emails:
        keyboard.inline_keyboard.append([InlineKeyboardButton(text=title, callback_data=f"showem_{e_id}")])
    await message.answer("📧 العناوين:", reply_markup=keyboard)

@router.callback_query(F.data.startswith("showem_"))
async def show_email_content(callback: CallbackQuery):
    e_id = int(callback.data.split('_')[1])
    e = next((x for x in get_emails() if x[0] == e_id), None)
    if e: await callback.message.answer(f"📌 {e[1]}:\n`{e[2]}`", parse_mode="Markdown")
    await callback.answer()   

@router.message(F.text == "إحصائيات الحسابات")
async def show_admin_stats(message: Message):
    if str(message.from_user.id) != str(ADMIN_ID):
        return
    try:
        stats = get_admin_stats()
        h_2fa, h_wif = get_file_counts()
        
        text = (f"📊 تقرير لوحة التحكم الإداري الكامل\n\n"
                f"👥 إجمالي المشتركين: {stats[9]}\n\n"
                f"📦 المخزون الخام:\n"
                f"• 2FA جاهز: {h_2fa} | WIF جاهز: {h_wif}\n\n"
                f"✅ النتائج المحققة (من القاعدة):\n"
                f"• 2FA سليمة: {stats[1]} | محظور: {stats[2]}\n"
                f"• WIF سليمة: {stats[3]} | محظور: {stats[4]}\n"
                f"• كوكي فيسبوك سليم: {stats[5]}\n"
                f"• إيميل 2FA سليم: {stats[6]}\n\n"
                f"🟢 حالة النظام:\n"
                f"• متواجدون الآن: {stats[7]}\n"
                f"• نشطوا خلال آخر 24 ساعة: {stats[8]}")
        
        await message.answer(text, parse_mode="Markdown")

    except Exception as e:
        await message.answer(f"❌ حدث خطأ أثناء جلب البيانات:\n{str(e)}")
@router.message(FacebookCookiesProcess.waiting_for_cookies)
async def check_cookies(message: Message, state: FSMContext):
    # 1. استخراج البيانات من الـ State والرسالة
    user_data = await state.get_data()
    cookies_text = message.text.strip()
    acc_id = user_data.get('acc_id')
    user_id = str(message.from_user.id)

    # 2. فحص التكرار (منع تكرار الحسابات)
    if is_duplicate(acc_id):
        await message.answer("⛔ هذا الحساب تم فحصه مسبقاً في النظام ولا يمكن استخدامه مجدداً!")
        await state.clear()
        return

    # 3. إرسال رسالة انتظار للمستخدم
    wait = await message.answer("⏳ جاري التحقق من الكوكيز، يرجى الانتظار...")
    
    try:
        # 4. استدعاء الدالة البرمجية (مع تمرير المعاملات الثلاثة المطلوبة)
        is_valid, msg = await check_fb_cookies(cookies_text, acc_id, user_id)
        
        # 5. حذف رسالة الانتظار
        await wait.delete()
        
        # 6. التعامل مع النتيجة
        if is_valid:
            # إذا كان التحقق ناجحاً، نعيد المستخدم للقائمة الرئيسية
            await message.answer(f"✅ {msg}", reply_markup=get_main_keyboard(message.from_user.id))
        else:
            # إذا فشل التحقق، نظهر الرسالة للمستخدم
            await message.answer(f"❌ {msg}")
            
    except Exception as e:
        # حذف رسالة الانتظار في حال حدوث خطأ برمجي
        if wait:
            await wait.delete()
        await message.answer(f"⚠️ خطأ تقني غير متوقع: {str(e)}")
        
    # 7. مسح الحالة دائماً بعد انتهاء العملية
    await state.clear()    
# --- دوال التحكم في طلب الحسابات والإلغاء (توضع في آخر handlers.py) ---

from database import is_user_banned, mark_account_failed, mark_account_success

# 1. دالة فحص المستخدم قبل إعطاء الحساب
async def can_request_account(user_id):
    if is_user_banned(user_id):
        return False, "🚫 لا يمكنك طلب حسابات، لقد تم حظرك بسبب تجاوز نسبة الحظر."
    return True, ""

# 2. دالة الإلغاء (يتم ربطها بزر الإلغاء في واجهتك)
async def cancel_current_work(user_id, bot):
    mark_account_failed(user_id) # احتساب الحساب كفاشل/محظور
    await bot.send_message(user_id, "⚠️ تم إلغاء العمل، وتم احتساب الحساب كمحظور في سجل تقييمك.")
    await check_and_ban_user(user_id, bot) # فحص هل وصل لنسبة الحظر

# 3. دالة معالجة النتيجة بعد التشييك
async def process_check_result(user_id, is_valid, bot):
    if is_valid:
        mark_account_success(user_id)
    else:
        mark_account_failed(user_id)
        # بعد تسجيل الفشل، نفحص هل وصل للـ 50%
        await check_and_ban_user(user_id, bot)    
@router.message(F.text == "Facebook 2FA WIF")
async def handle_wif_button(message: Message, state: FSMContext):
    # --- الحارس (شرط إيقاف الخدمة) ---
    if get_setting("status_fb_2fa_wif", "True") == "False":
        return await message.answer(
            "⚠️ خدمة Facebook 2FA WIF متوقفة حالياً للصيانة.", 
            reply_markup=message.reply_markup
        )
    # --------------------------------
    
    # 1. فحص الحظر
    if is_user_banned(message.from_user.id):
        return await message.answer("🚫 أنت محظور من استخدام البوت.")
    
    # 2. الاستيراد داخل الدالة
    from fb_wif_2fa_router import start_fb_wif
    
    # 3. تنفيذ الدالة داخل نطاق الدالة async
    await start_fb_wif(message, state)




@router.message(F.text == "مساعدة")
async def support_command(message: Message):
    # هذا الزر لن يظهر للأدمن، لكن احتياطاً نضع هذا الرد
    await message.answer("🛠 للتواصل مع الدعم يرجى مراسلة: @YourUsername")

@router.message(F.text == "الـ ID بتاعي")
async def id_command(message: Message):
    await message.answer(f"🆔 الـ ID الخاص بك هو: `{message.from_user.id}`", parse_mode="Markdown")
# هذا هو "المفتاح" الذي يربط ضغطة الزر بالمنطق البرمجي
@router.message(F.text == "Facebook 2FA WIF")
async def handle_wif_button(message: Message, state: FSMContext):
    # أولاً: التأكد من الصلاحية (نفس منطق الكوكيز)
    allowed, reason = await can_request_account(message.from_user.id)
    if not allowed:
        return await message.answer(reason)
    
    # ثانياً: استدعاء دالة الـ WIF التي تعمل بالفعل
    from fb_wif_logic import start_fb_wif
    await start_fb_wif(message, state)    
@router.message(F.text == "إحالاتي")
async def show_my_referrals(message: Message, state: FSMContext):
    await state.clear()
    try:
        user_id = str(message.from_user.id)
        
        # استخدام النظام الجديد للاتصال
        async with AsyncSessionLocal() as session:
            # جلب عدد الإحالات
            query_count = text("SELECT COUNT(*) FROM referrals WHERE referrer_id = :uid")
            result_count = await session.execute(query_count, {"uid": user_id})
            count = result_count.scalar() or 0
            
            # جلب الرصيد
            query_balance = text("SELECT ref_balance_pending FROM users WHERE user_id = :uid")
            result_balance = await session.execute(query_balance, {"uid": user_id})
            ref_balance = result_balance.scalar() or 0
        
        await message.answer(
            f"📊 **إحصائيات إحالاتك (الزوار):**\n\n"
            f"👥 عدد الحالات التي دعوتها: `{count}`\n"
            f"💰 رصيدك المعلق: `{ref_balance}`\n\n"
            f"🔗 رابطك الخاص: `https://t.me/bot_username?start={user_id}`",
            parse_mode="Markdown"
        )
    except Exception as e:
        await message.answer(f"⚠️ خطأ أثناء جلب البيانات: {str(e)}")

@router.message(F.text == "كشف_الملفات")
async def list_db_files(message: Message):
    # لا يحتاج اتصال بقاعدة البيانات
    files = [f for f in os.listdir('.') if f.endswith('.db')]
    await message.answer(f"الملفات الموجودة في المجلد:\n{', '.join(files)}")

@router.message(F.text == "/check")
async def check_all(message: Message):
    try:
        # استخدام النظام الجديد لجلب الجداول
        async with AsyncSessionLocal() as session:
            query = text("SELECT name FROM sqlite_master WHERE type='table';")
            result = await session.execute(query)
            tables = [row[0] for row in result.fetchall()]
            
        await message.answer(f"الجداول الموجودة حالياً في قاعدة البيانات هي: {', '.join(tables)}")
    except Exception as e:
        await message.answer(f"خطأ أثناء فحص الجداول: {str(e)}")

@router.message(F.text == "/find_referrals")
async def find_table(message: Message):
    found = False
    for file in os.listdir('.'):
        if file.endswith('.db'):
            try:
                conn = sqlite3.connect(file)
                cursor = conn.cursor()
                cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
                tables = [t[0] for t in cursor.fetchall()]
                if 'referrals' in tables:
                    await message.answer(f"✅ تم العثور على جدول 'referrals' داخل الملف: **{file}**")
                    found = True
                conn.close()
            except:
                continue
    if not found:
        await message.answer("❌ لم يتم العثور على جدول 'referrals' في أي ملف .db في المجلد.")  
 # هذا الجزء هو "المحرك" الذي يجعل النصوص تعمل
@router.message(F.text == "حظر مستخدم")
async def ban_command(message: Message, state: FSMContext):
    await message.answer("أرسل الآن الـ ID الخاص بالمستخدم الذي تريد حظره:")
    await state.set_state("waiting_for_ban")

@router.message(F.text == "فك حظر مستخدم")
async def unban_command(message: Message, state: FSMContext):
    await message.answer("أرسل الآن الـ ID الخاص بالمستخدم الذي تريد فك حظره:")
    await state.set_state("waiting_for_unban")

# تأكدي أن هذه الدوال موجودة أيضاً في ملفك لتنفيذ الحظر بعد إرسال الـ ID
@router.message(StateFilter("waiting_for_ban"))
async def execute_ban(message: Message, state: FSMContext):
    user_id = message.text
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    cursor.execute("UPDATE users SET is_banned = 1 WHERE user_id = ?", (user_id,))
    conn.commit()
    conn.close()
    await message.answer(f"🚫 تم حظر المستخدم `{user_id}` بنجاح.")
    await state.clear()

@router.message(StateFilter("waiting_for_unban"))
async def execute_unban(message: Message, state: FSMContext):
    user_id = message.text
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    cursor.execute("UPDATE users SET is_banned = 0 WHERE user_id = ?", (user_id,))
    conn.commit()
    conn.close()
    await message.answer(f"✅ تم فك حظر المستخدم `{user_id}` بنجاح.")
    await state.clear()   

    


        
    await state.clear()

# --- دالة الإحصائيات (كما هي تماماً مع تصحيح الـ return) ---
def get_stats_by_period(hours):
    hours = int(hours)
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    def get_count(t_type, t_status):
        try:
            query = "SELECT COUNT(*) FROM logs WHERE type=? AND status=? AND timestamp >= datetime('now', ?)"
            cursor.execute(query, (t_type, t_status, f'-{hours} hours'))
            res = cursor.fetchone()
            return res[0] if res and res[0] is not None else 0
        except: return 0
    s = [get_count('Facebook_2FA', 'success'), get_count('Facebook_2FA', 'failed'), get_count('fb_wif', 'success'), get_count('fb_wif', 'failed'), get_count('facebook_cookies', 'success'), get_count('facebook_email', 'success')]
    try:
        cursor.execute(f"SELECT COUNT(DISTINCT user_id) FROM logs WHERE timestamp >= datetime('now', '-{hours} hours') AND user_id != '{ADMIN_ID}'")
        res_active = cursor.fetchone()
        s.append(res_active[0] if (res_active and res_active[0] is not None) else 0)
    except: s.append(0)
    conn.close()
    c_2fa, c_wif = get_file_counts()
    s.extend([c_2fa, c_wif])
    return s

# --- أدوات الأدمن ---
@router.message(F.text == "أدوات الأدمن")
async def admin_panel(message: Message):
    if str(message.from_user.id) != str(ADMIN_ID): return
    kb = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="رفع ملف APK", callback_data="upload_apk")], [InlineKeyboardButton(text="إرسال إشعار للكل", callback_data="broadcast_msg")]])
    await message.answer("🛠️ لوحة تحكم الأدمن:", reply_markup=kb)

@router.callback_query(F.data == "upload_apk")
async def start_upload(callback: CallbackQuery, state: FSMContext):
    await callback.message.answer("📂 أرسلي ملف الـ APK:")
    await state.set_state("waiting_for_apk")

@router.message(StateFilter("waiting_for_apk"), F.document)
async def save_apk(message: Message, state: FSMContext):
    save_setting("apk_file_id", message.document.file_id)
    await message.answer("✅ تم حفظ التطبيق!")
    await state.clear()

@router.message(F.text == "تنزيل التطبيق (APK)")
async def download_apk(message: Message):
    file_id = get_setting("apk_file_id", None)
    if file_id: await message.answer_document(file_id)
    else: await message.answer("⚠️ لا يوجد تطبيق حالياً.")

# --- دوال البث والإشعارات ---
async def show_main_menu(message: Message):
    broadcast = get_active_broadcast()
    if broadcast and broadcast.get('active'):
        await message.answer(f"📢 **تنبيه هام:**\n\n{broadcast['text']}", reply_markup=InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="✅ موافق", callback_data="ack_broadcast")]]))
    await message.answer("🏠 القائمة الرئيسية:", reply_markup=get_main_keyboard(message.from_user.id))

# --- معالجة الحظر ---
@router.message(F.text == "حظر مستخدم")
async def ban_command(message: Message, state: FSMContext):
    await message.answer("أرسل الآن الـ ID الخاص بالمستخدم الذي تريد حظره:")
    await state.set_state("waiting_for_ban")

@router.message(F.text == "فك حظر مستخدم")
async def unban_command(message: Message, state: FSMContext):
    await message.answer("أرسل الآن الـ ID الخاص بالمستخدم الذي تريد فك حظره:")
    await state.set_state("waiting_for_unban")

@router.message(StateFilter("waiting_for_ban"))
async def execute_ban(message: Message, state: FSMContext):
    user_id = message.text
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    cursor.execute("UPDATE users SET is_banned = 1 WHERE user_id = ?", (user_id,))
    conn.commit()
    conn.close()
    await message.answer(f"🚫 تم حظر المستخدم `{user_id}` بنجاح.")
    await state.clear()

@router.message(StateFilter("waiting_for_unban"))
async def execute_unban(message: Message, state: FSMContext):
    user_id = message.text
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    cursor.execute("UPDATE users SET is_banned = 0 WHERE user_id = ?", (user_id,))
    conn.commit()
    conn.close()
    await message.answer(f"✅ تم فك حظر المستخدم `{user_id}` بنجاح.")
    await state.clear()

@router.message(F.text)
async def handle_everything(message: Message, state: FSMContext):
    # 1. الاستثناء (هذا السطر يحل المشكلة)
    if message.text == "🔍 فحص API":
        return

    # 2. التحقق من الحالة بأمان
    try:
        if (await state.get_state()) == UserStates.waiting_for_confirmation:
            await message.answer("⚠️ يرجى الضغط على زر 'موافق' في التنبيه الإداري قبل المتابعة.")
            return
    except:
        pass
        
    # هنا تكملة باقي الكود القديم الخاص بكِ...

# --- الدوال الخاصة بـ callback (تجنبت التكرار) ---
@router.callback_query(lambda c: c.data == 'delete_msg')
async def process_callback_delete(callback_query: CallbackQuery, state: FSMContext = None):
    await callback_query.message.delete()
    if state:
        await state.set_state(UserStates.working)
        await callback_query.answer("تم التفعيل!")
        await callback_query.message.answer("يمكنك الآن إكمال عملك بشكل طبيعي.")

# --- الهاندلر العام (في آخر الملف) ---
@router.message()
async def debug_all(message: Message):
    print(f"DEBUG: البوت استلم نص غير معروف: '{message.text}'")
 # --- المنظم المروري (ضعي هذا في نهاية ملف handlers.py) ---

    
    # 1. إذا كان المستخدم يضغط على الفحص أو الفيسبوك، نتجاهل هذه الدالة
    if "🔍 فحص API" in text or "Facebook Mail" in text:
        return

    # 2. إذا كنا في حالة الفيسبوك، نكمل العملية (أضيفي الحالة الخاصة بك هنا)
    current_state = await state.get_state()
    if current_state == FacebookCookiesProcess.waiting_for_email_or_phone:
        # هنا سيتم معالجة الإيميل تلقائياً إذا كانت الحالة نشطة
        # ضعي هنا منطق المعالجة الخاص بكِ
        return

    # 3. أي رسالة أخرى غير معروفة، نضعها في Debug
    print(f"DEBUG: رسالة غير معروفة: {text}")  
import asyncio
from aiogram import Router, F
from aiogram.filters import CommandStart
from aiogram.types import Message, ReplyKeyboardMarkup, KeyboardButton
from aiogram.fsm.context import FSMContext

router = Router()

    