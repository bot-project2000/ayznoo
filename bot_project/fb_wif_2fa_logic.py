import asyncio
from fb_logic import check_fb_with_cookies

async def check_fb_wif_cookies(fb_id, cookies, user_id, fn, ln, key_2fa, account_type='2fa_wif'):
    """
    هذه الدالة تقوم بمنطق فحص حسابات WIF.
    """
    try:
        # استدعاء الدالة الأساسية من fb_logic
        is_active, msg, img_path = await check_fb_with_cookies(
            fb_id, cookies, user_id, fn, ln, key_2fa, account_type
        )
        return is_active, msg, img_path
        
    except Exception as e:
        return False, f"خطأ في منطق WIF: {str(e)}", None