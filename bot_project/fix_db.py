import sqlite3

def add_missing_column():
    # تأكدي من اسم ملف قاعدة البيانات هنا
    conn = sqlite3.connect('bot_pro.db') 
    cursor = conn.cursor()
    try:
        # محاولة إضافة العمود الجديد
        cursor.execute("ALTER TABLE users ADD COLUMN ref_balance_pending FLOAT DEFAULT 0.0")
        conn.commit()
        print("تم إضافة العمود ref_balance_pending بنجاح!")
    except sqlite3.OperationalError as e:
        print(f"العمود موجود بالفعل أو حدث خطأ: {e}")
    finally:
        conn.close()

if __name__ == "__main__":
    add_missing_column()