import os
import asyncio
import secrets
import string
import pyotp, random
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton, FSInputFile
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from sqlalchemy import select, update
from db_core import AsyncSessionLocal
from db_models import User
from database import (update_success_db, log_failed_or_banned_db, log_operation, 
                      save_2fa_mail_to_file, is_duplicate, add_to_processed, get_final_pass, get_flexible_pass, save_account_smart)
from utils import fetch_code_by_len
from config import MOTIVATION_MSGS
from faker import Faker
from states import UserStates

fb_2fa_router = Router()
fake = Faker('en_US')

# هذه هي الدالة التي يبحث عنها ملف handlers.py
async def check_fb_2fa_cookies(cookies, key_2fa, name, first_name, user_id, contact, acc_id, password):
    # --- ضعي هنا المنطق البرمجي الخاص بكِ للتحقق ---
    # يجب أن تعيد الدالة قيمتين: (Boolean, String)
    # مثال للتجربة:
    try:
        # ضعي كود التحقق الخاص بك هنا
        return True, "تم التحقق من الحساب بنجاح!"
    except Exception as e:
        return False, f"خطأ في التحقق: {str(e)}"

class F1(StatesGroup):
    s1 = State(); s2 = State(); s3 = State()

def get_and_remove_account(file_name):
    # تحديد المسار الكامل للملف بناءً على موقع ملف البوت
    base_dir = os.path.dirname(os.path.abspath(__file__))
    file_path = os.path.join(base_dir, file_name)
    
    print(f"DEBUG: البوت يبحث عن الملف في: {file_path}")
    
    if not os.path.exists(file_path):
        print(f"DEBUG: ❌ الملف غير موجود في المسار: {file_path}")
        return None
        
    with open(file_path, 'r', encoding='utf-8') as f:
        lines = f.readlines()
        
    if not lines:
        print(f"DEBUG: ⚠️ الملف موجود لكنه فارغ!")
        return None
        
    account = lines[0].strip()
    
    # تحديث الملف
    with open(file_path, 'w', encoding='utf-8') as f:
        f.writelines(lines[1:])
        
    print(f"DEBUG: ✅ تم سحب حساب بنجاح: {account}")
    return account

def get_code_kb():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="كود 5", callback_data="get_5"), InlineKeyboardButton(text="كود 6", callback_data="get_6")],
        [InlineKeyboardButton(text="❌ محظور", callback_data="ban_account")]
    ])

@fb_2fa_router.message(F.text == "فيسبوك 2fa")
async def start_fb_2fa(message: Message, state: FSMContext):
    current_state = await state.get_state()
    if current_state == UserStates.waiting_for_confirmation:
        return await message.answer("⚠️ يرجى الضغط على زر 'موافق' في التنبيه الإداري قبل المتابعة.")
    
    user_id = message.from_user.id
    async with AsyncSessionLocal() as session:
        result = await session.execute(select(User).where(User.user_id == user_id))
        u_data = result.scalar()
        if u_data and u_data.banned: return

    acc_line = get_and_remove_account('accounts_2fa.txt')
    if not acc_line: return await message.answer("❌ لا توجد حسابات متوفرة في ملف accounts_2fa.txt.")
    
    acc = acc_line.split('|')
    new_pw = get_final_pass('set_fb_2fa')
    fn, ln = fake.first_name(), fake.last_name()
    
    async with AsyncSessionLocal() as session:
        await session.execute(update(User).where(User.user_id == user_id).values(has_active_session=True))
        await session.commit()

    await state.update_data(email=acc[0], email_pw=acc[1], token=acc[2], client_id=acc[3], fb_pw=new_pw, fn=fn, ln=ln)
    text = f"✅ حساب جديد:\n👤 `{fn} {ln}`\n📧 `{acc[0]}`\n🔑 `{new_pw}`\n\nاختر طول الكود:"
    await message.answer(text, parse_mode="Markdown", reply_markup=get_code_kb())

@fb_2fa_router.callback_query(F.data.in_(["get_5", "get_6"]))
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
        await state.set_state(F1.s1)
    else: await call.answer("❌ فشل سحب الكود.", show_alert=True)

@fb_2fa_router.message(F1.s1)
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
        await state.set_state(F1.s2)
    except: await message.answer("❌ مفتاح 2FA غير صالح.", reply_markup=get_code_kb())

@fb_2fa_router.message(F1.s2)
async def get_id(message: Message, state: FSMContext):
    data = await state.get_data()
    await state.update_data(fb_id=message.text.strip())
    text = (f"✅ **البيانات الحالية:**\n📧 `{data['email']}`\n🆔 `{message.text.strip()}`\n\n👈 تم استلام الـ ID، أرسل الآن الكوكيز:")
    await message.answer(text, parse_mode="Markdown", reply_markup=get_code_kb())
    await state.set_state(F1.s3)

@fb_2fa_router.message(F1.s3)
async def finish(message: Message, state: FSMContext):
    # --- استيراد محلي لكسر حلقة التداخل (Circular Import) ---
    from fb_logic import check_fb_with_cookies, finalize_account_check
    
    data = await state.get_data()
    user_id = message.from_user.id
    username = message.from_user.username or message.from_user.first_name
    cookies = message.text.strip()
    fb_id = data.get('fb_id')
    
    # سحب الباسورد المحدث لحظياً من القاعدة
    current_pw = get_flexible_pass('set_2fa')
    print(f"DEBUG: الباسورد الذي سيتم استخدامه في الفحص والحفظ الآن هو: {current_pw}")

    if is_duplicate(fb_id):
        await message.answer("⛔ هذا الحساب تم فحصه مسبقاً!")
        await state.clear()
        return

    wait_msg = await message.answer("🔍 جارٍ فحص الحساب...")
    try:
        is_active, msg, img_path = await asyncio.wait_for(check_fb_with_cookies(fb_id, cookies, str(user_id)), timeout=90.0)
        await wait_msg.delete()
        
        await finalize_account_check(str(user_id), '2fa', is_active, data.get('fn'), data.get('ln'), cookies)
        
        if is_active:
            add_to_processed(fb_id, str(user_id))
            
            # --- استخدام نظام الحفظ الذكي الجديد ---
            data['cookies'] = cookies
            save_account_smart("Facebook_2FA", str(user_id), username, data, current_pw)
            # -------------------------------------
            
            today_total = update_success_db(str(user_id))
            log_operation(str(user_id), "success", "Facebook_2FA")
            
            await message.answer(f"✅ {msg}\n🎉 {today_total} حساب!\n💖 {random.choice(MOTIVATION_MSGS)}")
        else:
            log_failed_or_banned_db(str(user_id))
            log_operation(str(user_id), "failed", "Facebook_2FA")
            await message.answer(f"⛔ {msg}")
            if img_path and os.path.exists(img_path):
                await message.answer_photo(FSInputFile(img_path))
                os.remove(img_path)
    except Exception as e:
        await message.answer(f"⚠️ خطأ تقني: {str(e)}")
    
    async with AsyncSessionLocal() as session:
        await session.execute(update(User).where(User.user_id == user_id).values(has_active_session=False))
        await session.commit()
    await state.clear()

@fb_2fa_router.callback_query(F.data == "ban_account")
async def ban_account_callback(call: CallbackQuery, state: FSMContext):
    user_id = call.from_user.id
    log_failed_or_banned_db(str(user_id))
    log_operation(str(user_id), "failed", "Facebook_2FA")
    await call.message.edit_text("⛔ تم إبلاغ الأدمن بحظر هذا الحساب.")
    async with AsyncSessionLocal() as session:
        await session.execute(update(User).where(User.user_id == user_id).values(has_active_session=False))
        await session.commit()
    await state.clear()