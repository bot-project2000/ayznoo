import os
import sqlite3
import secrets
import string
import traceback
import asyncio
import random
from datetime import datetime, timedelta
from aiogram.types import KeyboardButton, ReplyKeyboardMarkup
# استيراد دالة الفحص من ملف منطق العمل الخاص بكِ

# دالة توليد باسورد عشوائي (لتجنب الـ NameError)
def generate_random_pass(length=12):
    """توليد باسورد عشوائي آمن"""
    try:
        alphabet = string.ascii_letters + string.digits
        return ''.join(secrets.choice(alphabet) for _ in range(length))
    except Exception:
        traceback.print_exc()
        return "default_pass" # باسورد احتياطي في حال حدوث خطأ

# --- قفل الأمان المطور ---
def sqlite3_connect_disabled(*args, **kwargs):
    print("\n⚠️ تنبيه: تم رصد محاولة اتصال قديمة بـ sqlite3!")
    traceback.print_stack()  # سيعرض لنا اسم الدالة التي تحاول الاتصال
    # بدلاً من إيقاف البوت، سنقوم فقط بطباعة تحذير
    print("⚠️ تم اعتراض الطلب. يرجى تحديث هذه الدالة لتستخدم db_core.\n")
    return None # إرجاع None بدلاً من إيقاف البوت فوراً
# توحيد مسار القاعدة الجديدة
DB_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'bot_pro.db')
ADMIN_ID = "1317387414"
DB_FILE = "bot_pro.db"

def init_db():
    # تم تعطيل كود التهيئة القديم بالكامل
    # conn = sqlite3.connect(DB_FILE)
    # cursor = conn.cursor()
    # cursor.execute("DROP TABLE IF EXISTS users")
    # cursor.execute("""
    #     CREATE TABLE users (
    #     user_id TEXT PRIMARY KEY,
    #     has_active_session INTEGER DEFAULT 0
    #     )
    # """)
    
    # دالة فارغة لتجنب أخطاء التنسيق
    pass
    print("✅ تم تخطي إنشاء الجداول القديمة (النظام الجديد يعمل بـ db_core.py)")
# ---------------------------------------------------------
# تم تعطيل تعريف الجداول القديم - يتم الآن استخدام db_core.py
# ---------------------------------------------------------
# def create_old_table():
#     """
#     user_id TEXT PRIMARY KEY,
#     attempts INTEGER DEFAULT 0,
#     success INTEGER DEFAULT 0,
#     banned INTEGER DEFAULT 0,
#     has_active_session INTEGER DEFAULT 0,
#     balance_pending REAL DEFAULT 0.0,
#     ref_balance_pending REAL DEFAULT 0.0,
#     balance_available REAL DEFAULT 0.0,
#     ref_balance_available REAL DEFAULT 0.0,
#     vodafone_number TEXT DEFAULT NULL
#     """
#     pass
# ---------------------------------------------------------

# --- الدوال الجديدة لنظام الباسورد المرن والتجميد ---

def get_final_pass(pass_type):
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    # نطلب العمود 'password' لأن هذا هو الاسم الذي استخدمتِه في الجدول
    cursor.execute("SELECT password FROM password_settings WHERE pass_type = ?", (pass_type,))
    result = cursor.fetchone()
    conn.close()
    
    if result:
        return result[0] # يعيد الباسورد
    else:
        return "123456" # الباسورد الافتراضي

def get_password_config(pass_type):
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    #cursor.execute("# CREATE TABLE password_settings (pass_type TEXT PRIMARY KEY, mode TEXT, password TEXT)")
    cursor.execute("SELECT mode, password FROM password_settings WHERE pass_type=?", (pass_type,))
    res = cursor.fetchone()
    conn.close()
    return res if res else ('random', None)

def get_final_pass(pass_type):
    import random, string
    mode, saved_pass = get_password_config(pass_type)
    if mode == 'custom' and saved_pass:
        return saved_pass
    else:
        return ''.join(random.choices(string.ascii_letters + string.digits, k=12))

def init_db():
    # تم تعطيل الجداول القديمة. النظام الجديد يعتمد على db_core.py
    print("✅ تم تخطي إنشاء الجداول (النظام الجديد يعمل بـ db_core.py)")
# استدعاء دالة التهيئة عند بدء التشغيل
init_db()

# دالة للاتصال (تستخدمها باقي دوال البوت)
def get_file_counts():
    try:
        count_2fa = 0
        count_wif = 0
        if os.path.exists("accounts_2FA.txt"):
            with open("accounts_2FA.txt", "r", encoding="utf-8") as f:
                count_2fa = len([line for line in f if line.strip()])
        if os.path.exists("accountsWIF.txt"):
            with open("accountsWIF.txt", "r", encoding="utf-8") as f:
                count_wif = len([line for line in f if line.strip()])
        return count_2fa, count_wif
    except:
        return 0, 0

def get_stats_by_period(hours):
    hours = int(hours)
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    
    def get_count(t_type, t_status):
        query = "SELECT COUNT(*) FROM logs WHERE type=? AND status=? AND timestamp >= datetime('now', ?)"
        cursor.execute(query, (t_type, t_status, f'-{hours} hours'))
        res = cursor.fetchone()
        # التأكد من أن res ليست None وأنها تحتوي على قيمة
        return res[0] if (res and res[0] is not None) else 0

    s = [
        get_count('Facebook_2FA', 'success'),
        get_count('Facebook_2FA', 'failed'),
        get_count('fb_wif', 'success'),
        get_count('fb_wif', 'failed'),
        get_count('facebook_cookies', 'success'),
        get_count('facebook_email', 'success')
    ]
    
    # حساب المستخدمين النشطين
    cursor.execute(f"SELECT COUNT(DISTINCT user_id) FROM logs WHERE timestamp >= datetime('now', '-{hours} hours') AND user_id != '{ADMIN_ID}'")
    res = cursor.fetchone()
    # التحقق الآمن من نتيجة الاستعلام
    s.append(res[0] if (res and res[0] is not None) else 0)
    
    conn.close()
    
    c2, cw = get_file_counts()
    s.extend([c2, cw])
    return s

def get_account_from_file(acc_type):
    file_name = "accounts_2FA.txt" if acc_type == "2fa" else "accountsWIF.txt"
    try:
        if not os.path.exists(file_name): return None
        with open(file_name, "r", encoding="utf-8") as f:
            lines = [line.strip() for line in f if line.strip()]
        if not lines: return None
        account = lines.pop(0)
        with open(file_name, "w", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")
        return account
    except:
        return None
# --- الدوال المساعدة لمنع التكرار ---
def add_to_processed(fb_id, user_id):
    conn = sqlite3.connect(DB_FILE)
    try:
        cursor = conn.cursor()
        cursor.execute("INSERT OR IGNORE INTO processed_accounts (fb_id, user_id) VALUES (?, ?)", (fb_id, user_id))
        conn.commit()
    except Exception as e:
        print(f"خطأ في إضافة الحساب للقائمة المعالجة: {e}")
    finally:
        conn.close()

def is_duplicate(fb_id):
    conn = sqlite3.connect(DB_FILE)
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT 1 FROM processed_accounts WHERE fb_id = ?", (fb_id,))
        return cursor.fetchone() is not None
    except Exception as e:
        print(f"خطأ في فحص التكرار: {e}")
        return False
    finally:
        conn.close()

# --- دالة تسجيل العمليات ---
def log_operation(user_id, status, op_type):
    conn = sqlite3.connect(DB_FILE)
    try:
        cursor = conn.cursor()
        now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        cursor.execute("INSERT INTO logs (user_id, status, type, timestamp) VALUES (?, ?, ?, ?)", 
                       (user_id, status, op_type, now_str))
        conn.commit()
    except Exception as e:
        print(f"خطأ في تسجيل العملية: {e}")
    finally:
        conn.close()

# --- دالة حالة الجلسة ---
def set_session_status(user_id, status_value):
    conn = sqlite3.connect(DB_FILE)
    try:
        cursor = conn.cursor()
        cursor.execute("UPDATE users SET has_active_session = ? WHERE user_id = ?", (status_value, user_id))
        conn.commit()
    except Exception as e:
        print(f"خطأ في تحديث حالة الجلسة: {e}")
    finally:
        conn.close()

# --- دالة الإحصائيات ---
def get_stats_last_24h():
    conn = sqlite3.connect(DB_FILE)
    try:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT COUNT(*) FROM logs 
            WHERE status = 'success' 
            AND timestamp >= datetime('now', 'localtime', '-1 day')
        """)
        result = cursor.fetchone()[0]
        return result if result is not None else 0
    except Exception as e:
        print(f"خطأ في جلب الإحصائيات: {e}")
        return 0
    finally:
        conn.close()

# --- دالة تسجيل العمليات ---
def log_operation(user_id, status, op_type):
    conn = sqlite3.connect(DB_FILE)
    try:
        cursor = conn.cursor()
        now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        cursor.execute("INSERT INTO logs (user_id, status, type, timestamp) VALUES (?, ?, ?, ?)", 
                       (user_id, status, op_type, now_str))
        conn.commit()
    except Exception as e:
        print(f"خطأ في تسجيل العملية: {e}")
    finally:
        conn.close()

# --- دالة حالة الجلسة ---
def set_session_status(user_id, status_value):
    conn = sqlite3.connect(DB_FILE)
    try:
        cursor = conn.cursor()
        cursor.execute("UPDATE users SET has_active_session = ? WHERE user_id = ?", (status_value, user_id))
        conn.commit()
    except Exception as e:
        print(f"خطأ في تحديث حالة الجلسة: {e}")
    finally:
        conn.close()

# --- دالة الإحصائيات ---
def get_stats_last_24h():
    conn = sqlite3.connect(DB_FILE)
    try:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT COUNT(*) FROM logs 
            WHERE status = 'success' 
            AND timestamp >= datetime('now', 'localtime', '-1 day')
        """)
        result = cursor.fetchone()[0]
        return result if result is not None else 0
    except Exception as e:
        print(f"خطأ في جلب الإحصائيات: {e}")
        return 0
    finally:
        conn.close()

def get_stats_last_24h():
    conn = sqlite3.connect(DB_FILE)
    try:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT COUNT(*) FROM logs 
            WHERE status = 'success' 
            AND timestamp >= datetime('now', 'localtime', '-1 day')
        """)
        result = cursor.fetchone()[0]
        return result if result is not None else 0
    except Exception as e:
        print(f"خطأ في جلب الإحصائيات: {e}")
        return 0
    finally:
        conn.close()

def get_stats_last_24h():
    conn = sqlite3.connect(DB_FILE)
    try:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT COUNT(*) FROM logs 
            WHERE status = 'success' 
            AND timestamp >= datetime('now', 'localtime', '-1 day')
        """)
        result = cursor.fetchone()[0]
        return result if result is not None else 0
    except Exception as e:
        print(f"خطأ في جلب الإحصائيات: {e}")
        return 0
    finally:
        conn.close()

def set_session_status(user_id, status_value):
    conn = sqlite3.connect(DB_FILE)
    try:
        cursor = conn.cursor()
        cursor.execute("UPDATE users SET has_active_session = ? WHERE user_id = ?", (status_value, user_id))
        conn.commit()
    except Exception as e:
        print(f"خطأ في تحديث الجلسة: {e}")
    finally:
        conn.close()
    #cursor.execute('''# CREATE TABLE users (
# ---------------------------------------------------------
# الأسطر التالية معطلة لأننا نستخدم النظام الجديد (db_core.py)
# ---------------------------------------------------------
#             user_id TEXT PRIMARY KEY, attempts INTEGER DEFAULT 0, success INTEGER DEFAULT 0, 
#             banned INTEGER DEFAULT 0, last_date TEXT, today_success INTEGER DEFAULT 0, 
#             today_failed INTEGER DEFAULT 0, balance REAL DEFAULT 0.0, hold_balance REAL DEFAULT 0.0, 
#             ref_balance REAL DEFAULT 0.0, vodafone_number TEXT DEFAULT NULL, 
#             total_global_attempts INTEGER DEFAULT 0, total_global_failed INTEGER DEFAULT 0, 
#             has_active_session INTEGER DEFAULT 0,
#             balance_pending REAL DEFAULT 0.0, ref_balance_pending REAL DEFAULT 0.0,
#             balance_available REAL DEFAULT 0.0, ref_balance_available REAL DEFAULT 0.0)''')
#
#     # cursor.execute('''# CREATE TABLE logs (
#             user_id TEXT, status TEXT, type TEXT, timestamp DATETIME)''')
#     # cursor.execute('''# CREATE TABLE referrals (referrer_id TEXT, referred_id TEXT UNIQUE, reg_date TEXT DEFAULT (date('now')))''')
#     # cursor.execute('''# CREATE TABLE withdrawals_archive (
#             id INTEGER PRIMARY KEY AUTOINCREMENT, user_id TEXT, username TEXT, 
#             amount REAL, vodafone_number TEXT, date DATETIME)''')
#     # cursor.execute('''# CREATE TABLE settings (key PRIMARY KEY, value TEXT)''')
#     # cursor.execute('''# CREATE TABLE tutorials (id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT, media_id TEXT, m_type TEXT)''')
#     # cursor.execute('''# CREATE TABLE bots (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT, link TEXT)''')
#     # cursor.execute('''# CREATE TABLE emails (id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT, content TEXT)''')
#     # cursor.execute('''# CREATE TABLE sheets (id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT, link TEXT, date TEXT)''')
#
#     # conn.commit()
#     # conn.close()
# --- دوال الأرصدة والإحالات الجديدة ---
def update_pending_balance(user_id, amount):
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    cursor.execute('UPDATE users SET balance_pending = balance_pending + ? WHERE user_id = ?', (amount, user_id))
    conn.commit()
    conn.close()

def process_referral_bonus(user_id, amount):
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    cursor.execute("SELECT referrer_id FROM referrals WHERE referred_id = ?", (user_id,))
    row = cursor.fetchone()
    if row:
        referrer_id = row[0]
        bonus = amount * 0.10
        cursor.execute('UPDATE users SET ref_balance_pending = ref_balance_pending + ? WHERE user_id = ?', (bonus, referrer_id))
    conn.commit()
    conn.close()

def process_withdrawal_completion(user_id, username, amount, phone):
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    cursor.execute("INSERT INTO withdrawals_archive (user_id, username, amount, vodafone_number, date) VALUES (?, ?, ?, ?, ?)",
                   (user_id, username, amount, phone, datetime.now()))
    cursor.execute("UPDATE users SET balance_available = 0, ref_balance_available = 0 WHERE user_id = ?", (user_id,))
    conn.commit()
    conn.close()

def get_users_with_balance_over_500():
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    cursor.execute("SELECT user_id, (balance_available + ref_balance_available), vodafone_number FROM users WHERE (balance_available + ref_balance_available) >= 500")
    data = cursor.fetchall()
    conn.close()
    return data

# --- الدوال الأساسية ---
def get_user_db(user_id):
    conn = sqlite3.connect(DB_FILE)
    # استخدام Row لجعل البيانات قابلة للاستعلام
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    
    cursor.execute('SELECT * FROM users WHERE user_id = ?', (user_id,))
    row = cursor.fetchone()
    
    conn.close()
    
    # التحويل إلى قاموس حقيقي هنا يحل مشكلة الـ .get()
    if row:
        return dict(row)
    return None
    
    cursor.execute('SELECT * FROM users WHERE user_id = ?', (user_id,))
    row = cursor.fetchone()
    
    conn.close()
    return row # الآن يمكنك استخدام row.get("banned")
    
    # 1. التأكد من وجود الأعمدة المطلوبة
    columns = ['attempts', 'success', 'banned', 'has_active_session', 'balance_pending', 
               'ref_balance_pending', 'balance_available', 'ref_balance_available', 'vodafone_number']
    
    for col in columns:
        try:
            cursor.execute(f"ALTER TABLE users ADD COLUMN {col} INTEGER DEFAULT 0")
        except sqlite3.OperationalError:
            pass # العمود موجود بالفعل
            
    # 2. محاولة جلب المستخدم
    cursor.execute('SELECT attempts, success, banned, has_active_session, balance_pending, ref_balance_pending, balance_available, ref_balance_available, vodafone_number FROM users WHERE user_id = ?', (user_id,))
    row = cursor.fetchone()
    
    # 3. إذا لم يوجد، أضفه
    if not row:
        cursor.execute('INSERT INTO users (user_id) VALUES (?)', (user_id,))
        conn.commit()
        row = (0, 0, 0, 0, 0.0, 0.0, 0.0, 0.0, None)
        
    conn.close()
    return row

def log_operation(user_id, status, op_type):
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    # تحويل الوقت إلى نص قياسي
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    cursor.execute("INSERT INTO logs (user_id, status, type, timestamp) VALUES (?, ?, ?, ?)", 
                   (user_id, status, op_type, now_str))
    conn.commit()
    conn.close()

def log_cookie_success(user_id):
    log_operation(user_id, "success", "facebook_cookies")

def update_success_db(user_id):
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    cursor.execute('UPDATE users SET today_success = today_success + 1, success = success + 1 WHERE user_id = ?', (user_id,))
    conn.commit()
    conn.close()

def get_stats_last_24h():
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    try:
        # 1. طباعة كل ما هو موجود في جدول logs لنتأكد من وجود بيانات
        cursor.execute("SELECT status, timestamp FROM logs ORDER BY id DESC LIMIT 5")
        rows = cursor.fetchall()
        print(f"DEBUG: آخر 5 سجلات في القاعدة هي: {rows}")
        
        # 2. الاستعلام
        cursor.execute("SELECT COUNT(*) FROM logs WHERE LOWER(status) = 'success' AND timestamp >= datetime('now', '-1 day')")
        result = cursor.fetchone()[0]
        
        print(f"DEBUG_STATS: النتيجة النهائية هي {result}")
        return result if result is not None else 0
    except Exception as e:
        print(f"خطأ: {e}")
        return 0
    finally:
        conn.close()
    
    return result if result is not None else 0

def set_session_status(user_id, status_value):
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    cursor.execute("UPDATE users SET has_active_session = ? WHERE user_id = ?", (status_value, user_id))
    conn.commit()
    conn.close()

def log_failed_or_banned_db(user_id):
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    cursor.execute('''UPDATE users SET today_failed = today_failed + 1, attempts = attempts + 1, 
                        total_global_attempts = total_global_attempts + 1, 
                        total_global_failed = total_global_failed + 1 WHERE user_id = ?''', (user_id,))
    conn.commit()
    conn.close()

def get_password_config(key_name):
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    cursor.execute("SELECT value FROM settings WHERE key = ?", (key_name,))
    row = cursor.fetchone()
    conn.close()
    return row[0] if row else "random"

# --- دوال الإدارة ---
def add_tutorial(title, media_id, m_type):
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    cursor.execute("INSERT INTO tutorials (title, media_id, m_type) VALUES (?, ?, ?)", (title, media_id, m_type))
    conn.commit()
    conn.close()

def get_tutorials():
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    cursor.execute("SELECT id, title, media_id, m_type FROM tutorials")
    data = cursor.fetchall()
    conn.close()
    return data

def delete_tutorial_db(t_id):
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    cursor.execute("DELETE FROM tutorials WHERE id = ?", (t_id,))
    conn.commit()
    conn.close()

def add_bot(name, link):
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    cursor.execute("INSERT INTO bots (name, link) VALUES (?, ?)", (name, link))
    conn.commit()
    conn.close()

def get_bots():
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    cursor.execute("SELECT id, name, link FROM bots")
    data = cursor.fetchall()
    conn.close()
    return data

def delete_bot(b_id):
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    cursor.execute("DELETE FROM bots WHERE id = ?", (b_id,))
    conn.commit()
    conn.close()

def add_email(title, content):
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    cursor.execute("INSERT INTO emails (title, content) VALUES (?, ?)", (title, content))
    conn.commit()
    conn.close()

def get_emails():
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    cursor.execute("SELECT id, title, content FROM emails")
    data = cursor.fetchall()
    conn.close()
    return data

def delete_email(e_id):
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    cursor.execute("DELETE FROM emails WHERE id = ?", (e_id,))
    conn.commit()
    conn.close()

def save_cookie_to_file(user_name, user_id, contact, acc_id, password, cookies):
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with open("accounts_cookies.txt", "a", encoding="utf-8") as f:
        f.write(f"{timestamp}|{user_name}|{user_id}|{contact}|{acc_id}|{password}|{cookies}\n")

def save_2fa_mail_to_file(user_name, user_id, contact, acc_id, password, cookies):
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with open("fb_mail_2fa.txt", "a", encoding="utf-8") as f:
        f.write(f"{timestamp}|{user_name}|{user_id}|{contact}|{acc_id}|{password}|{cookies}\n")

# -- اضافة دالة تحديث الكاش --
def update_user_vodafone(user_id, number):
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    cursor.execute("UPDATE users SET vodafone_number = ? WHERE user_id = ?", (number, user_id))
    conn.commit()
    conn.close()
def get_admin_stats():
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    
    # 1. الهوت ميل (قراءة من الملف)
    hotmail_count = 0
    try:
        if os.path.exists("accounts.txt"):
            with open("accounts.txt", "r", encoding="utf-8") as f:
                hotmail_count = len(f.readlines())
    except:
        hotmail_count = 0

    # 2. دالة مساعدة لتجنب الأخطاء
    def get_count(query):
        cursor.execute(query)
        result = cursor.fetchone()[0]
        return result if result is not None else 0

    # 3. جلب البيانات من القاعدة
    fb_2fa_ok = get_count("SELECT COUNT(*) FROM logs WHERE type='fb_2fa' AND status='success'")
    fb_2fa_banned = get_count("SELECT COUNT(*) FROM logs WHERE type='fb_2fa' AND status='banned'")
    
    # هنا أضفنا استعلامات لـ WIF التي سألتِ عنها سابقاً
    fb_wif_ok = get_count("SELECT COUNT(*) FROM logs WHERE type='fb_wif' AND status='success'")
    fb_wif_banned = get_count("SELECT COUNT(*) FROM logs WHERE type='fb_wif' AND status='banned'")
    
    fb_cookies_ok = get_count("SELECT COUNT(*) FROM logs WHERE type='facebook_cookies' AND status='success'")
    fb_email_ok = get_count("SELECT COUNT(*) FROM logs WHERE type='facebook_email' AND status='success'")
    
    active_now = get_count("SELECT COUNT(*) FROM users WHERE has_active_session = 1")
    active_24h = get_count("SELECT COUNT(DISTINCT user_id) FROM logs WHERE timestamp >= datetime('now', '-24 hours')")
    
    # 4. إجمالي المشتركين (الطلب الجديد)
    total_users = get_count("SELECT COUNT(*) FROM users")
    
    conn.close()
    
    # إرجاع كافة البيانات في قائمة واحدة مرتبة
    return [hotmail_count, fb_2fa_ok, fb_2fa_banned, fb_wif_ok, fb_wif_banned, fb_cookies_ok, fb_email_ok, active_now, active_24h, total_users]
    return hotmail_count, fb_2fa_ok, fb_2fa_banned, fb_cookies_ok, fb_email_ok, active_now, active_24h
# دالة إضافة حساب لفترة الانتظار 72 ساعة
def add_to_pending_database(user_id, account_type, cookies, fn, ln):
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    # نحسب وقت انتهاء الـ 72 ساعة من الآن
    cursor.execute("""
        INSERT INTO pending_checks (user_id, account_type, cookies, fn, ln, expiry_time)
        VALUES (?, ?, ?, ?, ?, datetime('now', '+3 days'))
    """, (user_id, account_type, cookies, fn, ln))
    conn.commit()
    conn.close()

# دالة سحب الحسابات اللي عدى عليها 72 ساعة
def get_expired_accounts():
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM pending_checks WHERE expiry_time <= datetime('now')")
    rows = cursor.fetchall()
    conn.close()
    return rows

# دالة حذف الحساب بعد ما نخلص تشييكه (عشان ما يفضلش يتشيك كل مرة)
def delete_from_pending(entry_id):
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    cursor.execute("DELETE FROM pending_checks WHERE id = ?", (entry_id,))
    conn.commit()
    conn.close()   
# --- دوال نظام الـ 72 ساعة (المشوار الواحد) ---

# إضافة حساب جديد لجدول الانتظار
def add_to_pending_database(user_id, account_type, cookies, fn, ln):
    conn = sqlite3.connect(DB_FILE)
    try:
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO pending_checks (user_id, account_type, cookies, fn, ln, expiry_time)
            VALUES (?, ?, ?, ?, ?, datetime('now', '+3 days'))
        """, (user_id, account_type, cookies, fn, ln))
        conn.commit()
    except Exception as e:
        print(f"خطأ في إضافة الحساب للانتظار: {e}")
    finally:
        conn.close()

# سحب كل الحسابات التي مر عليها 72 ساعة
def get_expired_accounts():
    conn = sqlite3.connect(DB_FILE)
    try:
        cursor = conn.cursor()
        # نختار الحسابات التي حان وقت فحصها النهائي
        cursor.execute("SELECT * FROM pending_checks WHERE expiry_time <= datetime('now')")
        rows = cursor.fetchall()
        return rows
    finally:
        conn.close()

# حذف الحساب بعد انتهاء الفحص النهائي (للتنظيف)
def delete_from_pending(entry_id):
    conn = sqlite3.connect(DB_FILE)
    try:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM pending_checks WHERE id = ?", (entry_id,))
        conn.commit()
    finally:
        conn.close()
# --- دوال نظام الكنترول والحظر ---

def cancel_current_work(user_id, bot):
    # تسجيل الفشل عند إلغاء العملية
    mark_account_failed(user_id)
    return True

def process_check_result(user_id, is_valid, bot):
    # تقييم النتيجة وتحديث قاعدة البيانات
    if is_valid:
        mark_account_success(user_id)
    else:
        mark_account_failed(user_id)
        # هنا يتم استدعاء دالة الحظر التلقائي
        check_and_ban_user(user_id, bot)
    return True
def can_request_account(user_id):
    # التحقق قبل البدء
    if is_user_banned(user_id):
        return False, "🚫 لا يمكنك طلب حسابات، لقد تم حظرك بسبب تجاوز نسبة الفشل."
    return True, ""

def can_request_account(user_id):
    # التحقق من الحظر مع استثناء الأدمن
    if is_user_banned(user_id):
        # استثناء: إذا كان المستخدم هو الأدمن، لا نحظره حتى لو كانت القيمة 1
        if str(user_id) == "1317387414": # تأكدي من وضع الـ ID الخاص بكِ هنا
            return True, ""
        return False, "🚫 لا يمكنك طلب حسابات، لقد تم حظرك بسبب تجاوز نسبة الفشل."
    return True, ""

def is_user_banned(user_id):
    # نفتح الاتصال بقاعدة البيانات
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    
    # نستخدم اسم العمود الصحيح 'banned' كما وجدناه في جدول الـ users
    cursor.execute("SELECT banned FROM users WHERE user_id = ?", (str(user_id),))
    result = cursor.fetchone()
    
    conn.close()
    
    # إذا وجدنا النتيجة وكانت قيمتها 1، فهو محظور
    if result and result[0] == 1:
        return True
    return False

def mark_account_success(user_id):
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    cursor.execute("UPDATE users SET total_count = total_count + 1 WHERE user_id = ?", (str(user_id),))
    conn.commit()
    conn.close()

def mark_account_failed(user_id):
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    cursor.execute("UPDATE users SET total_count = total_count + 1, banned_count = banned_count + 1 WHERE user_id = ?", (str(user_id),))
    conn.commit()
    conn.close()

def check_and_ban_user(user_id, bot):
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    cursor.execute("SELECT total_count, banned_count FROM users WHERE user_id = ?", (str(user_id),))
    row = cursor.fetchone()
    conn.close()
    if row:
        total, failed = row
        if total >= 10 and (failed / total) >= 0.5:
            conn = sqlite3.connect(DB_FILE)
            cursor = conn.cursor()
            cursor.execute("UPDATE users SET is_banned = 1 WHERE user_id = ?", (str(user_id),))
            conn.commit()
            conn.close()
def reset_daily_stats():
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    # تأكدي من أسماء الأعمدة في جدول الـ users عندك
    cursor.execute("UPDATE users SET today_success = 0, today_failed = 0")
    conn.commit()
    conn.close()         
# --- بدلاً من الفوضى السابقة، استخدمي هذا الترتيب ---

def get_file_counts():
    def count_lines(filename):
        try:
            with open(filename, 'r', encoding='utf-8') as f:
                return len(f.readlines())
        except FileNotFoundError:
            return 0
            
    # الآن نستدعي الدالة الداخلية ونرجع القيم
    return count_lines("accounts_2FA.txt"), count_lines("accountsWIF.txt")

def init_db():
    #conn = sqlite3.connect(DB_FILE)
    #cursor = conn.cursor()
    #cursor.execute("# CREATE TABLE users (user_id TEXT PRIMARY KEY, has_active_session INTEGER DEFAULT 0)")
    # أضيفي هنا باقي جداولك
    conn.commit()
    conn.close()

def get_admin_stats():
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    
def get_count(query):
        try:
            cursor.execute(query)
            result = cursor.fetchone()[0]
            return result if result is not None else 0
        except:
            return 0

def get_account_from_file(acc_type):
    file_name = "accounts_2FA.txt" if acc_type == "2fa" else "accountsWIF.txt"
    try:
        with open(file_name, "r", encoding="utf-8") as f:
            lines = [line.strip() for line in f if line.strip()]
        
        if not lines:
            return None
            
        account = lines.pop(0) 
        
        with open(file_name, "w", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")
            
        return account
    except FileNotFoundError:
        return None
def log_operation(user_id, status, op_type):
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    
    # خطوة حماية إضافية: التأكد من وجود جدول السجلات قبل الإدخال
    cursor.execute("""
        # CREATE TABLE logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT, 
            user_id TEXT, 
            status TEXT, 
            type TEXT, 
            timestamp DATETIME
        )
    """)
    
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    cursor.execute("INSERT INTO logs (user_id, status, type, timestamp) VALUES (?, ?, ?, ?)", 
                   (str(user_id), status, op_type, now_str))
    
    conn.commit()
    conn.close()   
# ضعي هذا في نهاية ملف database.py
import os
from datetime import datetime, timedelta

def get_file_counts():
    files = {'2fa': 'accounts_2FA.txt', 'wif': 'accountsWIF.txt'}
    counts = {}
    for key, filename in files.items():
        if os.path.exists(filename):
            with open(filename, 'r', encoding='utf-8') as f:
                counts[key] = sum(1 for line in f if line.strip())
        else:
            counts[key] = 0
    return counts['2fa'], counts['wif']

def get_stats_by_time(hours=None):
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    
    # فلتر الوقت
    time_filter = f"WHERE timestamp >= datetime('now', '-{hours} hours')" if hours else ""
    
    def get_count_db(status):
        cursor.execute(f"SELECT COUNT(*) FROM logs {time_filter} {'AND' if time_filter else 'WHERE'} status = '{status}'")
        return cursor.fetchone()[0]

    # المصفوفة s بالترتيب الذي طلبتِه
    s = [
        get_count_db('Facebook_2FA_success'), # 0
        get_count_db('Facebook_2FA_failed'),  # 1
        get_count_db('fb_wif_success'),       # 2
        get_count_db('fb_wif_failed'),        # 3
        get_count_db('facebook_cookies_success'), # 4
        get_count_db('facebook_email_success')    # 5
    ]
    
    conn.close()
    
    # جلب أعداد الأكونتات من الملفات
    c_2fa, c_wif = get_file_counts()
    s.extend([c_2fa, c_wif]) # 6, 7
    return s     
  # أضيفي هذه الدوال في نهاية database.py
def save_setting(key, value):
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    #cursor.execute("# CREATE TABLE settings (key TEXT PRIMARY KEY, value TEXT)")
    cursor.execute("REPLACE INTO settings (key, value) VALUES (?, ?)", (key, str(value)))
    conn.commit()
    conn.close()

from sqlalchemy import text
from db_core import AsyncSessionLocal

async def get_setting(key, default=None):
    async with AsyncSessionLocal() as session:
        # تنفيذ الاستعلام باستخدام النظام الجديد
        query = text("SELECT value FROM settings WHERE key = :key")
        result = await session.execute(query, {"key": key})
        row = result.scalar()
    
    # تنظيف القيمة (مثلما فعلتِ في الكود القديم)
    result_val = row.strip() if row else default
    return result_val
def get_active_broadcast():
    # يمكنك ربطها بقاعدة بيانات حقيقية، حالياً هي تعمل كحالة تجريبية
    return {"active": True, "text": "يرجى العلم بوجود تحديثات جديدة في البوت."}   
# --- (كود الدوال القديمة الخاصة بكِ موجود هنا بالأعلى) ---

    # التأكد من تنظيف القيمة من أي مسافات
    result = row[0].strip() if row and row[0] else default
    return result 

# --- (أضيفي الدالة الجديدة هنا في الأسفل) ---
def get_active_broadcast():
    # يمكنك ربطها بقاعدة بيانات حقيقية، حالياً هي تعمل كحالة تجريبية
    return {"active": True, "text": "يرجى العلم بوجود تحديثات جديدة في البوت."}
def get_all_users_direct():
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    # جربي استخدام اسم الجدول الصحيح الذي عندك (users)
    cursor.execute("SELECT user_id FROM users")
    results = cursor.fetchall()
    conn.close()
    return results
def add_new_user_to_db(user_id):
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    # تأكدي أن اسم الجدول هو 'users' كما تستخدمينه في الدوال الأخرى
    cursor.execute("INSERT OR IGNORE INTO users (user_id) VALUES (?)", (str(user_id),))
    conn.commit()
    conn.close()  
def add_user_to_db(user_id):
    #conn = sqlite3.connect('bot_pro.db')
    cursor = conn.cursor()
    cursor.execute("INSERT OR IGNORE INTO users (user_id) VALUES (?)", (str(user_id),))
    conn.commit()
    conn.close()
    print(f"✅ تم تسجيل المستخدم {user_id} في bot_pro.db")
def set_password_config(pass_type, mode, value=None):
    #conn = sqlite3.connect(r"D:\cpa\bot_project\bot_pro.db")
    cursor = conn.cursor()
    #cursor.execute("# CREATE TABLE password_settings (pass_type TEXT PRIMARY KEY, mode TEXT, password TEXT)")
    cursor.execute("INSERT OR REPLACE INTO password_settings VALUES (?, ?, ?)", (pass_type, mode, value))
    conn.commit()
    conn.close()

def get_password_config(pass_type):
    #conn = sqlite3.connect(r"D:\cpa\bot_project\bot_pro.db")
    cursor = conn.cursor()
    cursor.execute("SELECT mode, password FROM password_settings WHERE pass_type=?", (pass_type,))
    res = cursor.fetchone()
    conn.close()
    return res if res else ('random', None)                  
def get_final_pass(pass_type):
    #conn = sqlite3.connect(r"D:\cpa\bot_project\bot_pro.db")
    cursor = conn.cursor()
    # جلب الإعدادات من جدول password_settings
    #cursor.execute("# CREATE TABLE password_settings (pass_type TEXT PRIMARY KEY, mode TEXT, password TEXT)")
    cursor.execute("SELECT mode, password FROM password_settings WHERE pass_type=?", (pass_type,))
    res = cursor.fetchone()
    conn.close()
    
    if res and res[0] == 'custom':
        return res[1]
    else:
        # التوليد العشوائي القديم في حال كان النظام random
        import random, string
        return ''.join(random.choices(string.ascii_letters + string.digits, k=12))
def get_final_pass(pass_type):
    import sqlite3, random, string
    # نستخدم المسار الصحيح لقاعدة البيانات
    db_path = r"D:\cpa\bot_project\bot_pro.db"
    
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # استعلام عن الإعدادات
        cursor.execute("SELECT mode, password FROM password_settings WHERE pass_type=?", (pass_type,))
        res = cursor.fetchone()
        conn.close()
        
        if res and res[0] == 'custom':
            return res[1] # إرجاع الباسورد الثابت
        else:
            # إرجاع الباسورد العشوائي إذا كان النظام على وضع random أو لم يوجد إعداد
            return ''.join(random.choices(string.ascii_letters + string.digits, k=12))
            
    except Exception as e:
        print(f"DEBUG: خطأ في دالة get_final_pass: {e}")
        # في حالة حدوث أي خطأ، نرجع باسورد عشوائي لضمان عدم توقف البوت
        return ''.join(random.choices(string.ascii_letters + string.digits, k=12))
def add_admin_with_permissions(user_id, permissions):
    # permissions: نص مثل "all" أو قائمة صلاحيات مثل "screen,ban,password"
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    #cursor.execute("# CREATE TABLE admin_permissions (user_id TEXT PRIMARY KEY, permissions TEXT)")
    cursor.execute("INSERT OR REPLACE INTO admin_permissions VALUES (?, ?)", (str(user_id), permissions))
    conn.commit()
    conn.close()

def check_permission(user_id, action):
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    cursor.execute("SELECT permissions FROM admin_permissions WHERE user_id=?", (str(user_id),))
    res = cursor.fetchone()
    conn.close()
    if res and (res[0] == "all" or action in res[0]):
        return True
    return False      
def get_flexible_pass(pass_type):
    conn = sqlite3.connect(r"D:\cpa\bot_project\bot_pro.db")
    cursor = conn.cursor()
    # جلب الإعدادات بناءً على النوع
    cursor.execute("SELECT mode, password FROM password_settings WHERE pass_type = ?", (pass_type,))
    result = cursor.fetchone()
    conn.close()
    
    # --- كاشف الأخطاء (هام جداً) ---
    print(f"DEBUG: فحص القاعدة للنوع {pass_type} -> النتيجة: {result}")
    
    # التحقق من وجود السجل وأن الوضع هو مخصص (custom)
    if result and result[0] == 'custom':
        return str(result[1]) # إرجاع الباسورد المخصص
    
    # إذا لم يوجد أو كان عشوائياً
    return generate_random_pass()
def force_fix_password(pass_type, new_password):
    conn = sqlite3.connect(r"D:\cpa\bot_project\bot_pro.db")
    cursor = conn.cursor()
    # 1. حذف أي سجل قديم لضمان عدم وجود تكرار
    cursor.execute("DELETE FROM password_settings WHERE pass_type = ?", (pass_type,))
    # 2. إدخال الباسورد الجديد يدوياً وإجبارياً
    cursor.execute("INSERT INTO password_settings (pass_type, mode, password) VALUES (?, ?, ?)", (pass_type, 'custom', new_password))
    conn.commit()
    conn.close()
    print(f"DEBUG: تم تثبيت الباسورد {new_password} للنوع {pass_type} إجبارياً.")  
def save_account_smart(service_name, user_id, username, data, current_pw):
    today = datetime.now().strftime("%Y-%m-%d")
    
    # هنا نحدد القوالب بناءً على نوع الخدمة
    if service_name == "Facebook_2FA_WIF" or service_name == "Facebook_2FA":
        # بيانات كاملة (8 أعمدة)
        line = f"{user_id}:{data['email']}:{data['fb_id']}:{current_pw}:{data.get('sec', 'N/A')}:{data['email']}:{data.get('email_pw', 'N/A')}:{data['cookies']}"
    
    elif service_name == "Facebook_Cookies":
        # بيانات كوكيز (أقل، مثلاً 4 أعمدة)
        line = f"{user_id}:{data['fb_id']}:N/A:{data['cookies']}"
        
    elif service_name == "Facebook_Email":
        # بيانات إيميل فقط (مثلاً 5 أعمدة)
        line = f"{user_id}:{data['email']}:{data.get('email_pw', 'N/A')}:N/A:N/A"
    
    else:
        # قالب افتراضي لأي شيء آخر
        line = f"{user_id}:{data.get('email', 'N/A')}:{data.get('fb_id', 'N/A')}:{current_pw}:{data['cookies']}"

    # الحفظ (كما هو موضح سابقاً)
    filename = f"{today}_{user_id}_{username}.txt"
    daily_file = os.path.join(service_name, "Daily_Reports", filename)
    user_archive = os.path.join(service_name, "Users_Archive", f"{username}_{user_id}")
    os.makedirs(user_archive, exist_ok=True)
    user_file = os.path.join(user_archive, "all_accounts.txt")
    
    with open(daily_file, "a", encoding="utf-8") as f: f.write(line + "\n")
    with open(user_file, "a", encoding="utf-8") as f: f.write(line + "\n")    
async def check_72_hours_task():
    # استيراد محلي هنا يكسر حلقة الاستيراد الدائري مع fb_logic.py
    from fb_logic import check_fb_with_cookies
    
    print("⏳ بدء عملية التشييك الفعلي للحسابات القديمة...")
    services = ["Facebook_2FA", "Facebook_2FA_WIF", "Facebook_Cookies", "Facebook_Email"]
    
    for service in services:
        daily_reports_path = os.path.join(service, "Daily_Reports")
        if not os.path.exists(daily_reports_path): 
            continue
            
        for filename in os.listdir(daily_reports_path):
            file_path = os.path.join(daily_reports_path, filename)
            
            # التحقق من عمر الملف (72 ساعة)
            if datetime.now() - datetime.fromtimestamp(os.path.getctime(file_path)) > timedelta(hours=72):
                print(f"🔍 جاري فحص ملف: {filename}")
                
                try:
                    with open(file_path, "r", encoding="utf-8") as f:
                        lines = f.readlines()
                    
                    for line in lines:
                        parts = line.strip().split(':')
                        if len(parts) < 2: continue
                        user_id = parts[0]
                        
                        is_active = False
                        # التشييك يعتمد على نوع الخدمة
                        try:
                            if service == "Facebook_Cookies":
                                cookies = parts[3]
                                fb_id = parts[1]
                                is_active, _, _ = await check_fb_with_cookies(fb_id, cookies, user_id)
                            # يمكن إضافة باقي الخدمات هنا لاحقاً
                        except Exception as e:
                            print(f"خطأ أثناء فحص الحساب {parts[1]}: {e}")
                            is_active = False
                        
                        if is_active:
                            print(f"✅ الحساب {parts[1]} فعال! جاري تحديث الرصيد...")
                            update_pending_balance(user_id, 1.25)
                        else:
                            print(f"❌ الحساب {parts[1]} تم إغلاقه.")
                    
                    # مسح الملف بعد انتهاء المعالجة
                    os.remove(file_path)
                except Exception as e:
                    print(f"خطأ أثناء معالجة ملف {filename}: {e}")

    print("✅ تم الانتهاء من التشييك الفعلي وتحديث الأرصدة.")