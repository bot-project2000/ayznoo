import os

services = ["Facebook_2FA_WIF", "Facebook_2FA", "Facebook_Cookies", "Facebook_Email"]
subfolders = ["Daily_Reports", "Users_Archive"]

for service in services:
    for sub in subfolders:
        os.makedirs(os.path.join(service, sub), exist_ok=True)

os.makedirs("تشييك_بعد_72_ساعة", exist_ok=True)
os.makedirs("فيلد_بعد_72_ساعة", exist_ok=True)

print("✅ تم بناء الهيكل بالكامل بنجاح.")
input("اضغطي Enter للخروج...")