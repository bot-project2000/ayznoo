from aiogram.types import ReplyKeyboardRemove
from utils import generate_random_name, generate_random_password
import asyncio, os, random, sqlite3, logging, aiohttp
from playwright.async_api import async_playwright
from datetime import datetime
from aiogram import Router, F
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import Message, FSInputFile
from database import update_pending_balance, process_referral_bonus, add_to_pending_database, DB_FILE, save_account_smart
# منعت تنفيذ السطر التالي لأنه يسبب خطأ الاستيراد الدائري
# from fb_logic import check_live_via_api

fb_cookies_router = Router()

class CookieState(StatesGroup):
    waiting_for_email = State()
    waiting_for_id = State()
    waiting_for_cookies = State()

MOTIVATION_MSGS = [
    "عاش يا بطلة! ⚡", "ممتازة جداً! ✨", "شغل عالي! 💎", 
    "برافو عليكِ! 👑", "سرعة وأداء! 🔥", "شغل احترافي! 🌟",
    "الله أكبر! 🚀", "طاقة وإنجاز! 🎈", "وحش الحسابات! 🎉", "أداء يفرح! 🌸"
]

MAX_CONCURRENT_BROWSERS = 15
semaphore = asyncio.Semaphore(MAX_CONCURRENT_BROWSERS)

# دالة أرشفة النتائج المالية
async def finalize_account_check(user_id, account_type, is_valid, fn, ln, cookies):
    price = 1.25
    if is_valid:
        path = f"accounts/instant_valid/{account_type}"
        os.makedirs(path, exist_ok=True)
        with open(os.path.join(path, "instant_valid.txt"), "a", encoding="utf-8") as f:
            f.write(f"{datetime.now()} | {user_id} | {fn} {ln} | {cookies}\n")
    add_to_pending_database(user_id, account_type, cookies, fn, ln)
    if is_valid:
        update_pending_balance(user_id, price)
        process_referral_bonus(user_id, price)

@fb_cookies_router.message(F.text.contains("Facebook Cookies"))
async def start_fb_cookies(message: Message, state: FSMContext):
    # --- الحارس ---
    from database import get_setting
    status = str(get_setting("status_fb_cookies", "True")).strip().lower()
    if status == "false":
        return await message.answer("⚠️ خدمة Facebook Cookies متوقفة حالياً للصيانة.", reply_markup=message.reply_markup)
    
    print("DEBUG: دخلت دالة الكوكيز بنجاح")
    
    await state.clear()
    
    # توليد البيانات
    name = generate_random_name() 
    
    # محاولة جلب الباسورد من القاعدة أولاً
    try:
        from database import get_final_pass
        password = get_final_pass('set_fb_cookies')
        # إذا كانت القاعدة فارغة، نستخدم العشوائي كخطة بديلة
        if not password or password == "error_pass":
            password = generate_random_password()
    except:
        # في حال حدوث أي خطأ في الاتصال بالقاعدة، نعود للعشوائي لكي لا يتوقف البوت
        password = generate_random_password()
        
    print(f"DEBUG: تم اعتماد البيانات: {name} - {password}")
    
    await state.update_data(gen_name=name, gen_pass=password)
    
    from aiogram.types import ReplyKeyboardMarkup, KeyboardButton
    cancel_kb = ReplyKeyboardMarkup(keyboard=[[KeyboardButton(text="إلغاء")]], resize_keyboard=True, one_time_keyboard=True)
    
    msg = (f"👤 **بيانات الحساب المقترحة (للنسخ):**\n\n"
           f"الاسم: `{name}`\n"
           f"الباسورد: `{password}`\n\n"
           f"--- أرسلي البريد الإلكتروني أو رقم الهاتف الآن:")
    
    await message.answer(msg, parse_mode="Markdown", reply_markup=cancel_kb)
    await state.set_state(CookieState.waiting_for_email)
    print("DEBUG: تم إرسال الرسالة للمستخدم")

@fb_cookies_router.message(F.text == "إلغاء")
async def cancel_handler(message: Message, state: FSMContext):
    # 1. مسح الحالة لمنع البوت من انتظار أي بيانات
    await state.clear()
    
    # 2. استيراد دالة الكيبورد الرئيسي من ملف handlers.py
    # تأكدي أن اسم الملف هو handlers.py واسم الدالة هو get_main_keyboard
    from handlers import get_main_keyboard
    
    # 3. إرسال رسالة التأكيد مع استعادة الكيبورد الرئيسي
    await message.answer(
        "❌ تم إلغاء العملية والعودة للقائمة الرئيسية.", 
        reply_markup=get_main_keyboard(message.from_user.id)
    )

@fb_cookies_router.message(CookieState.waiting_for_email)
async def get_email(message: Message, state: FSMContext):
    await state.update_data(email=message.text)
    await message.answer("🆔 أرسلي الـ ID الخاص بالحساب:")
    await state.set_state(CookieState.waiting_for_id)

@fb_cookies_router.message(CookieState.waiting_for_id)
async def get_id(message: Message, state: FSMContext):
    await state.update_data(fbid=message.text)
    await message.answer("🍪 الآن أرسلي الكوكيز:")
    await state.set_state(CookieState.waiting_for_cookies)

@fb_cookies_router.message(CookieState.waiting_for_cookies)
async def process_cookies(message: Message, state: FSMContext):
    data = await state.get_data()
    cookies = message.text.strip()
    user_id = str(message.from_user.id)
    username = message.from_user.username or message.from_user.first_name
    
    wait_msg = await message.answer("🔍 جارٍ فحص الحساب...")
    is_valid, msg, img = await check_fb_with_cookies(data['fbid'], cookies, user_id)
    if is_valid:
        data['fb_id'] = data['fbid']
        data['cookies'] = cookies
        save_account_smart("Facebook_Cookies", user_id, username, data, "N/A")
        await finalize_account_check(message.from_user.id, "cookies", True, "User", "Account", cookies)
    await wait_msg.delete()
    await message.answer(msg)
    if img and os.path.exists(img): await message.answer_photo(FSInputFile(img))
    await state.clear()

# محرك الفحص باستخدام Playwright
async def check_fb_with_cookies(fb_id, cookies_string, user_id):
    async with semaphore:
        if not os.path.exists("screenshots"): os.makedirs("screenshots")
        path = f"screenshots/{user_id}_{fb_id}_{datetime.now().timestamp()}.png"
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            try:
                context = await browser.new_context(user_agent="Mozilla/5.0")
                cookies = []
                for item in cookies_string.split(';'):
                    if '=' in item:
                        n, v = item.strip().split('=', 1)
                        cookies.append({"name": n, "value": v, "domain": ".facebook.com", "path": "/"})
                await context.add_cookies(cookies)
                page = await context.new_page()
                await page.goto("https://m.facebook.com/", timeout=60000)
                await asyncio.sleep(5)
                await page.screenshot(path=path)
                if await page.query_selector('div[role="main"]'):
                    return True, f"✅ سليم! {random.choice(MOTIVATION_MSGS)}", None
                return False, "⚠️ الحساب غير صالح.", path
            except Exception as e:
                return False, f"⚠️ خطأ: {e}", None
            finally: await browser.close()

# وظيفة إعادة التشييك التلقائي
async def re_check_in_browser(cookies_string):
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        try:
            context = await browser.new_context()
            cookies = []
            for item in cookies_string.split(';'):
                if '=' in item:
                    n, v = item.strip().split('=', 1)
                    cookies.append({"name": n, "value": v, "domain": ".facebook.com", "path": "/"})
            await context.add_cookies(cookies)
            page = await context.new_page()
            await page.goto("https://m.facebook.com/", timeout=30000)
            await asyncio.sleep(3)
            return "valid" if await page.query_selector('div[role="main"]') else "banned"
        except: 
            return "banned"
        finally: 
            await browser.close()

# وظيفة التشييك السريع عبر API
import aiohttp

async def check_live_via_api(fb_id):
    try:
        url = f"https://dongvanfb.net/check_live_uid?uid={fb_id}"
        async with aiohttp.ClientSession() as session:
            async with session.get(url, timeout=10) as response:
                data = await response.json()
                return data.get('status') == 'live'
    except Exception as e:
        print(f"خطأ في الاتصال بالموقع: {e}")
        return False