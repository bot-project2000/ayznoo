import os
import asyncio
import secrets
import string
import pyotp
import random
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton, FSInputFile
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup

# استيرادات من ملفاتك الخاصة
from database import (
    get_user_db, set_session_status, update_success_db, 
    log_failed_or_banned_db, log_operation, 
    save_2fa_mail_to_file, is_duplicate, add_to_processed, 
    get_final_pass, get_flexible_pass
)
from utils import fetch_code_by_len, get_new_wif_account
from fb_wif_2fa_logic import check_fb_wif_cookies 
from fb_logic import finalize_account_check
from config import MOTIVATION_MSGS
from faker import Faker
from states import UserStates

fb_wif_router = Router()
fake = Faker('en_US')

# قفل التكرار: تتبع المستخدمين الذين يقومون بعملية سحب حالياً
processing_users = set()

class WIF1(StatesGroup):
    s1 = State(); s2 = State(); s3 = State()

def get_code_kb():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="كود 5", callback_data="get_5"), InlineKeyboardButton(text="كود 6", callback_data="get_6")],
        [InlineKeyboardButton(text="❌ محظور", callback_data="ban_account")]
    ])

@fb_wif_router.message(F.text.contains("Facebook 2FA WIF"))
async def start_fb_wif(message: Message, state: FSMContext):
    user_id = message.from_user.id
    
    # 1. نظام القفل: منع التكرار
    if user_id in processing_users:
        return
    processing_users.add(user_id)
    
    try:
        # 1. استيراد get_setting
        from database import get_setting
        status = str(await get_setting("status_fb_2fa_wif", "True")).strip().lower()
        
        if status == "false":
            return await message.answer("⚠️ خدمة Facebook 2FA WIF متوقفة حالياً للصيانة.")

        print(f"DEBUG: محاولة سحب حساب من WIF...")
        
        # 2. سحب الحساب من الملف
        acc_line = get_new_wif_account()
        
        if not acc_line:
            print("DEBUG: ❌ دالة get_new_wif_account أرجعت None (الملف فارغ أو غير موجود)!")
            return await message.answer("❌ لا توجد حسابات متوفرة في ملف WIF.")
        
        print(f"DEBUG: ✅ تم سحب الحساب بنجاح من WIF: {acc_line[:20]}...")
        
        # تقسيم البيانات
        acc = acc_line.split('|')
        if len(acc) < 4:
            return await message.answer(f"❌ تنسيق الحساب غير صحيح! (وجدنا {len(acc)} أجزاء فقط).")

        print(f"DEBUG: تم تفعيل دالة start_fb_wif بواسطة المستخدم: {message.from_user.id}")
        
        u_id_str = str(message.from_user.id)
        u_data = get_user_db(u_id_str)
        if u_data.get("banned") == 1: 
            return await message.answer("🚫 أنت محظور.")
        
        # --- استدعاء الباسورد مع الكاشف البرمجي ---
        new_pw = get_flexible_pass('set_wifi')
        print(f"DEBUG: البوت سحب الباسورد التالي من القاعدة: {new_pw}") 
        
        fn, ln = fake.first_name(), fake.last_name()
        set_session_status(u_id_str, 1)
        
        # تخزين البيانات
        await state.update_data(email=acc[0], email_pw=acc[1], token=acc[2], client_id=acc[3], fb_pw=new_pw, fn=fn, ln=ln)
        
        text = f"✅ حساب WIF جديد:\n👤 `{fn} {ln}`\n📧 `{acc[0]}`\n🔑 `{new_pw}`\n\nاختر طول الكود:"
        await message.answer(text, parse_mode="Markdown", reply_markup=get_code_kb())
        
    finally:
        # فك القفل
        processing_users.discard(user_id)

@fb_wif_router.callback_query(F.data.in_(["get_5", "get_6"]))
async def fetch_code(call: CallbackQuery, state: FSMContext):
    length = 5 if call.data == "get_5" else 6
    data = await state.get_data()
    await call.answer("جاري السحب...")
    code = await fetch_code_by_len(data['token'], data['client_id'], length)
    if code:
        await state.update_data(code=code)
        text = (f"✅ **بيانات الحساب:**\n👤 `{data['fn']} {data['ln']}`\n📧 `{data['email']}`\n"
                f"🔑 `{data['fb_pw']}`\n💠 كود الهوتميل: `{code}`\n\n👈 أرسل الآن مفتاح 2FA:")
        await call.message.edit_text(text, parse_mode="Markdown", reply_markup=get_code_kb())
        await state.set_state(WIF1.s1)
    else: await call.answer("❌ فشل سحب الكود.", show_alert=True)

@fb_wif_router.message(WIF1.s1)
async def get_2fa(message: Message, state: FSMContext):
    data = await state.get_data()
    clean_key = message.text.strip().replace(" ", "")
    try:
        totp = pyotp.TOTP(clean_key)
        generated_code = totp.now()
        await state.update_data(sec=clean_key)
        text = (f"✅ **بيانات الحساب:**\n👤 `{data['fn']} {data['ln']}`\n📧 `{data['email']}`\n🔑 `{data['fb_pw']}`\n💠 كود الهوتميل: `{data.get('code')}`\n"
                f"✅ الكود المولد: `{generated_code}`\n\n👈 أرسل الآن الـ ID:")
        await message.answer(text, parse_mode="Markdown", reply_markup=get_code_kb())
        await state.set_state(WIF1.s2)
    except: await message.answer("❌ مفتاح 2FA غير صالح.", reply_markup=get_code_kb())

@fb_wif_router.message(WIF1.s2)
async def get_id(message: Message, state: FSMContext):
    data = await state.get_data()
    await state.update_data(fb_id=message.text.strip())
    text = (f"✅ **البيانات الحالية:**\n📧 `{data['email']}`\n🆔 `{message.text.strip()}`\n\n👈 تم استلام الـ ID، أرسل الآن الكوكيز:")
    await message.answer(text, parse_mode="Markdown", reply_markup=get_code_kb())
    await state.set_state(WIF1.s3)

@fb_wif_router.message(WIF1.s3)
async def finish(message: Message, state: FSMContext):
    data = await state.get_data()
    user_id = str(message.from_user.id)
    username = message.from_user.username or message.from_user.first_name
    cookies = message.text.strip()
    fb_id = data.get('fb_id')
    
    # سحب الباسورد المحدث لحظياً من القاعدة
    current_pw = get_flexible_pass('set_wifi')
    print(f"DEBUG: الباسورد الذي سيتم استخدامه في الفحص والحفظ الآن هو: {current_pw}")

    if is_duplicate(fb_id):
        await message.answer("⛔ هذا الحساب تم فحصه مسبقاً في النظام ولا يمكن استخدامه مجدداً!")
        set_session_status(user_id, 0)
        await state.clear()
        return

    wait_msg = await message.answer("🔍 جارٍ فحص الحساب...")
    try:
        is_active, msg, img_path = await asyncio.wait_for(
            check_fb_wif_cookies(fb_id, cookies, user_id, data.get('fn'), data.get('ln'), data.get('sec'), '2fa_wif'), 
            timeout=90.0
        )
        await wait_msg.delete()
        
        if is_active:
            add_to_processed(fb_id, user_id)
            
            # --- التعديل الجديد: استخدام نظام الحفظ المركزي ---
            # سيقوم بحفظ البيانات في المجلد اليومي وأرشيف المستخدم تلقائياً
            save_account_smart("Facebook_2FA_WIF", user_id, username, data, current_pw)
            # ------------------------------------------------
            
            today_total = update_success_db(user_id)
            log_operation(user_id, "success", "Facebook_2FA_WIF")
            
            await message.answer(f"✅ {msg}\n🎉 {today_total} حساب!\n💖 {random.choice(MOTIVATION_MSGS)}")
        else:
            log_failed_or_banned_db(user_id)
            log_operation(user_id, "failed", "Facebook_2FA_WIF")
            await message.answer(f"⛔ {msg}")
            if img_path and os.path.exists(img_path):
                await message.answer_photo(FSInputFile(img_path))
                os.remove(img_path)
    except Exception as e:
        await message.answer(f"⚠️ خطأ تقني: {str(e)}")
    
    set_session_status(user_id, 0)
    await state.clear()

@fb_wif_router.callback_query(F.data == "ban_account")
async def ban_account_callback(call: CallbackQuery, state: FSMContext):
    user_id = str(call.from_user.id)
    log_failed_or_banned_db(user_id)
    log_operation(user_id, "failed", "Facebook_2FA_WIF")
    await call.message.edit_text("⛔ تم إبلاغ الأدمن بحظر هذا الحساب.")
    set_session_status(user_id, 0)
    await state.clear()