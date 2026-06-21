import os
import aiohttp
import re
import random
import string
import sqlite3

async def fetch_code_by_len(token, client_id, length):
    url_token = "https://login.live.com/oauth20_token.srf"
    data = {'client_id': client_id, 'refresh_token': token, 'grant_type': 'refresh_token', 'scope': 'https://graph.microsoft.com/mail.read'}
    try:
        async with aiohttp.ClientSession() as session:
            async with session.post(url_token, data=data) as resp:
                tok_data = await resp.json()
                acc_token = tok_data.get('access_token')
                if not acc_token: return None
            async with session.get('https://graph.microsoft.com/v1.0/me/messages?$top=20', headers={'Authorization': f'Bearer {acc_token}'}) as resp:
                mail_data = await resp.json()
                for msg in mail_data.get('value', []):
                    text = f"{msg.get('subject','')} {msg.get('bodyPreview','')}"
                    matches = re.findall(r'\d+', text)
                    for m in matches:
                        if len(m) == length: return m
    except: return None
    return None

def get_new_account():
    file_path = "accounts.txt"
    if not os.path.exists(file_path): return None
    with open(file_path, "r", encoding='utf-8') as f:
        lines = f.readlines()
    if not lines: return None
    
    account = lines[0].strip()
    with open(file_path, "w", encoding='utf-8') as f:
        f.writelines(lines[1:])
    return account

def get_new_wif_account():
    # هذا السطر يجعل المسار يبدأ دائماً من مجلد المشروع مهما كان مكان التشغيل
    base_dir = os.path.dirname(os.path.abspath(__file__))
    file_path = os.path.join(base_dir, "accountsWIF.txt")
    
    print(f"DEBUG: المسار الذي يحاول البوت الوصول إليه هو: {file_path}")
    
    if not os.path.exists(file_path):
        print(f"DEBUG: ❌ ملف 'accountsWIF.txt' غير موجود في: {file_path}")
        return None
        
    with open(file_path, "r", encoding="utf-8") as f:
        lines = [line.strip() for line in f.readlines() if line.strip()]
        
    if not lines:
        print("DEBUG: ⚠️ الملف موجود لكنه فارغ.")
        return None
    
    account = lines[0]
    
    # حذف الحساب بعد سحبه
    with open(file_path, "w", encoding="utf-8") as f:
        f.writelines([line + '\n' for line in lines[1:]])
        
    print(f"DEBUG: ✅ تم سحب الحساب بنجاح!")
    return account

def generate_random_name():
    first_names = ["Ali", "Sara", "Omar", "Laila", "Ahmed", "Nour", "Karim", "Huda"]
    last_names = ["Mohamed", "Hassan", "Ibrahim", "Mahmoud", "Fathy", "Said", "Ali", "Kamal"]
    return f"{random.choice(first_names)} {random.choice(last_names)}"

def generate_random_password(length=12):
    # نحاول جلب الباسورد من القاعدة الموحدة
    try:
        conn = sqlite3.connect(r"D:\cpa\bot_project\bot_database.db")
        cursor = conn.cursor()
        cursor.execute("SELECT password FROM password_settings WHERE pass_type = ?", ('set_fb_mail',))
        res = cursor.fetchone()
        conn.close()
        # إذا وجدنا باسورد محفوظ، نعيده فوراً (نلغي العشوائية)
        if res and res[0] and res[0] != 'random':
            return res[0]
    except:
        pass
    
    # الكود الأصلي للتوليد العشوائي (سيعمل فقط إذا كانت القاعدة فارغة)
    return ''.join(random.choices(string.ascii_letters + string.digits, k=length))