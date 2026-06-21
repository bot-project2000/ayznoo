print("DEBUG: أنا الملف الذي يتم تنفيذه حالياً!")
# 2. قراءة الباسورد مباشرة من القاعدة لتجاوز أي تضارب
    import sqlite3
    target_db = r"D:\cpa\bot_project\bot_pro.db"
    try:
        conn = sqlite3.connect(target_db)
        cursor = conn.cursor()
        cursor.execute("SELECT password FROM password_settings WHERE pass_type = ?", ('set_fb_mail',))
        res = cursor.fetchone()
        conn.close()
        
        print(f"DEBUG [المسار]: أحاول القراءة من {target_db}")
        print(f"DEBUG [النتيجة]: النتيجة المستخرجة من الجدول هي: {res}")
        
        if res and res[0] and res[0] != 'random':
            current_password = res[0]
        else:
            current_password = "Ayznoo"
    except Exception as e:
        current_password = "Ayznoo"
        print(f"DEBUG: خطأ في قراءة القاعدة مباشرة: {e}")
        else:
            from utils import generate_random_password
            current_password = generate_random_password()
    except Exception as e:
        from utils import generate_random_password
        current_password = generate_random_password()
        print(f"DEBUG: خطأ في قراءة القاعدة مباشرة: {e}")

    print(f"DEBUG [القراءة المباشرة]: الباسورد الذي سيتم استخدامه هو: {current_password}")

    # قائمتك التشجيعية الاحترافية
    titles = [
        "عاش يا بطلة! الله ينور عليكِ ⚡", "ممتازة جداً! استمري في الإبداع ✨",
        "شغل عالي أوي أوي! تسلم إيدك 💎", "برافو عليكِ يا شاطرة! كملي كدة 👑",
        "سرعة وأداء ملوش مثيل! عاش 🔥", "شغل احترافي بجد، فخور بيكِ 🌟",
        "الله أكبر عليكِ، النتيجة ممتازة 🚀", "طاقة وإنجاز ولا أروع! استمري 🎈",
        "وحش الحسابات بلا منازع! الله ينور 🎉", "عاش يا نجمة، أداء يفرح بجد 🌸"
    ]
    
    print(f"DEBUG: بدء عملية التحقق للحساب: {contact} | الاسم المتوقع: {expected_name}")
    async with async_playwright() as p:
        # إعداد المتصفح ليكون أكثر واقعية
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/126.0.0.0",
            viewport={"width": 1280, "height": 720}
        )
        
        # سكريبت لتجاوز اكتشاف الـ webdriver
        await context.add_init_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
        
        try:
            # معالجة الكوكيز
            cookies = json.loads(cookies_str) if cookies_str.strip().startswith("[") else []
            await context.add_cookies(cookies)
            
            page = await context.new_page()
            # التوجه المباشر لرابط البروفايل باستخدام الـ ID
            target_url = f"https://www.facebook.com/profile.php?id={acc_id}"
            print(f"DEBUG: التوجه إلى: {target_url}")
            await page.goto(target_url, timeout=60000)
            
            # 1. معالجة صفحة الـ 2FA
            if await page.query_selector('input[name="approvals_code"]'):
                print("DEBUG: تم اكتشاف صفحة 2FA، جاري إدخال الكود...")
                try:
                    totp = pyotp.TOTP(key_2fa.replace(" ", ""))
                    code = totp.now()
                    await page.fill('input[name="approvals_code"]', code)
                    await page.click('button[type="submit"]')
                    await page.wait_for_load_state("networkidle")
                    await page.wait_for_timeout(5000)
                except Exception as e:
                    return False, f"⚠️ فشل توليد كود الـ 2FA: {str(e)}"

            # 2. التأكد من الوصول بنجاح
            if "login" in page.url or "checkpoint" in page.url:
                await browser.close()
                return False, "❌ الكوكيز منتهية الصلاحية أو الحساب مقفل."

            # الحساب فعال (تم تجاوز الفحص بنجاح)
            print(f"DEBUG: تم التحقق بنجاح!")
            
            # إضافة الحساب للقائمة المعالجة
            add_to_processed(acc_id, telegram_id)
            
            # استدعاء دالة الأرشفة
            await finalize_account_check(telegram_id, 'mail', True, "", "")
            
            # 4. الحفظ في حال النجاح
            folder_name = "fb_mail_2fa_data"
            if not os.path.exists(folder_name):
                os.makedirs(folder_name)
            
            safe_name = re.sub(r'[^a-zA-Z0-9]', '', telegram_name)
            if not safe_name: safe_name = "User"
            file_path = os.path.join(folder_name, f"{safe_name}_{telegram_id}_M.txt")
            
            # الحفظ بالباسورد المسترجع من القاعدة (current_password)
            with open(file_path, "a", encoding="utf-8") as f:
                f.write(f"البريد: {contact} | الآيدي: {acc_id} | الباسورد: {current_password}\n")
                f.write(f"الكوكيز: {cookies_str}\n")
                f.write("-" * 50 + "\n")
            
            # حساب العدد
            with open(file_path, "r", encoding="utf-8") as f:
                count = len([line for line in f if "البريد:" in line])
            
            print("DEBUG: تم حفظ البيانات بنجاح.")
            await browser.close()
            
            # رسالة النجاح والتشجيع
            cheer = random.choice(titles)
            return True, (f"✅ تم التحقق من الحساب بنجاح!\n\n"
                          f"{cheer}\n"
                          f"📈 لقد أنجزتِ حتى الآن {count} حساباً بنجاح.")

        except Exception as e:
            print(f"DEBUG: حدث خطأ تقني: {str(e)}")
            try: await browser.close()
            except: pass
            return False, f"⚠️ حدث خطأ تقني: {str(e)}"
    # [تنبيه للسطر 131 لضمان توافق المشروع بالكامل]