import asyncio
import os
import aiohttp
import random
import string
import sqlite3
from datetime import datetime, timedelta
from aiogram import Bot, Dispatcher, types
from aiogram.types import ReplyKeyboardMarkup, KeyboardButton
from aiogram.filters import Command

BOT_TOKEN = os.getenv("BOT_TOKEN", "8255062222:AAFqUial2bBwmhmsVOZhaba08CvR1hf7HvU")
ADMIN_ID = int(os.getenv("ADMIN_ID", "8331063153"))
CARD_NAME = os.getenv("CARD_NAME", "پویا فعلی")
CARD_NUMBER = os.getenv("CARD_NUMBER", "6219861953928115")

PANEL_URL = os.getenv("PANEL_URL", "").rstrip("/").replace("/dashboard", "")
PANEL_USERNAME = os.getenv("PANEL_USERNAME", "")
PANEL_PASSWORD = os.getenv("PANEL_PASSWORD", "")

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

user_data = {}
test_users = set()
panel_token = None
token_expiry = None

def init_db():
    conn = sqlite3.connect('users.db')
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS users
                 (username TEXT PRIMARY KEY, telegram_id INTEGER, notified_data INTEGER DEFAULT 0, notified_expire INTEGER DEFAULT 0)''')
    conn.commit()
    conn.close()

def save_user_mapping(username: str, telegram_id: int):
    conn = sqlite3.connect('users.db')
    c = conn.cursor()
    c.execute('INSERT OR REPLACE INTO users (username, telegram_id, notified_data, notified_expire) VALUES (?, ?, 0, 0)', (username, telegram_id))
    conn.commit()
    conn.close()

def get_all_user_mappings():
    conn = sqlite3.connect('users.db')
    c = conn.cursor()
    c.execute('SELECT username, telegram_id, notified_data, notified_expire FROM users')
    users = c.fetchall()
    conn.close()
    return users

def update_notification_status(username: str, notified_data: int = None, notified_expire: int = None):
    conn = sqlite3.connect('users.db')
    c = conn.cursor()
    if notified_data is not None:
        c.execute('UPDATE users SET notified_data = ? WHERE username = ?', (notified_data, username))
    if notified_expire is not None:
        c.execute('UPDATE users SET notified_expire = ? WHERE username = ?', (notified_expire, username))
    conn.commit()
    conn.close()

def reset_notification_status(username: str):
    conn = sqlite3.connect('users.db')
    c = conn.cursor()
    c.execute('UPDATE users SET notified_data = 0, notified_expire = 0 WHERE username = ?', (username,))
    conn.commit()
    conn.close()

init_db()

main_menu = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text="🧪 دریافت تست")],
        [KeyboardButton(text="💳 خرید اشتراک")],
        [KeyboardButton(text="🔄 تمدید اشتراک")]
    ],
    resize_keyboard=True
)

buy_menu = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text="۱ ماهه"), KeyboardButton(text="۱ ماهه نامحدود")],
        [KeyboardButton(text="۳ ماهه")],
        [KeyboardButton(text="🔙 برگشت")]
    ],
    resize_keyboard=True
)

one_month_menu = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text="30 گیگ - 50 هزار تومان")],
        [KeyboardButton(text="40 گیگ - 60 هزار تومان")],
        [KeyboardButton(text="50 گیگ - 70 هزار تومان")],
        [KeyboardButton(text="60 گیگ - 80 هزار تومان")],
        [KeyboardButton(text="🔙 برگشت")]
    ],
    resize_keyboard=True
)

one_month_unlimited_menu = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text="تک کاربره - 100 هزار تومان")],
        [KeyboardButton(text="دو کاربره - 150 هزار تومان")],
        [KeyboardButton(text="سه کاربره - 200 هزار تومان")],
        [KeyboardButton(text="🔙 برگشت")]
    ],
    resize_keyboard=True
)

three_month_menu = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text="60 گیگ - 110 هزار تومان")],
        [KeyboardButton(text="90 گیگ - 160 هزار تومان")],
        [KeyboardButton(text="120 گیگ - 200 هزار تومان")],
        [KeyboardButton(text="150 گیگ - 250 هزار تومان")],
        [KeyboardButton(text="🔙 برگشت")]
    ],
    resize_keyboard=True
)

packages = {
    "30 گیگ - 50 هزار تومان": {"volume": "30 گیگ", "price": "50,000 تومان", "duration": "۱ ماهه", "data_limit_gb": 30, "expire_days": 30},
    "40 گیگ - 60 هزار تومان": {"volume": "40 گیگ", "price": "60,000 تومان", "duration": "۱ ماهه", "data_limit_gb": 40, "expire_days": 30},
    "50 گیگ - 70 هزار تومان": {"volume": "50 گیگ", "price": "70,000 تومان", "duration": "۱ ماهه", "data_limit_gb": 50, "expire_days": 30},
    "60 گیگ - 80 هزار تومان": {"volume": "60 گیگ", "price": "80,000 تومان", "duration": "۱ ماهه", "data_limit_gb": 60, "expire_days": 30},
    "تک کاربره - 100 هزار تومان": {"volume": "نامحدود (تک کاربره)", "price": "100,000 تومان", "duration": "۱ ماهه نامحدود", "data_limit_gb": 0, "expire_days": 30, "user_limit": 1},
    "دو کاربره - 150 هزار تومان": {"volume": "نامحدود (دو کاربره)", "price": "150,000 تومان", "duration": "۱ ماهه نامحدود", "data_limit_gb": 0, "expire_days": 30, "user_limit": 2},
    "سه کاربره - 200 هزار تومان": {"volume": "نامحدود (سه کاربره)", "price": "200,000 تومان", "duration": "۱ ماهه نامحدود", "data_limit_gb": 0, "expire_days": 30, "user_limit": 3},
    "60 گیگ - 110 هزار تومان": {"volume": "60 گیگ", "price": "110,000 تومان", "duration": "۳ ماهه", "data_limit_gb": 60, "expire_days": 90},
    "90 گیگ - 160 هزار تومان": {"volume": "90 گیگ", "price": "160,000 تومان", "duration": "۳ ماهه", "data_limit_gb": 90, "expire_days": 90},
    "120 گیگ - 200 هزار تومان": {"volume": "120 گیگ", "price": "200,000 تومان", "duration": "۳ ماهه", "data_limit_gb": 120, "expire_days": 90},
    "150 گیگ - 250 هزار تومان": {"volume": "150 گیگ", "price": "250,000 تومان", "duration": "۳ ماهه", "data_limit_gb": 150, "expire_days": 90},
}

async def get_panel_token():
    global panel_token, token_expiry
    
    if panel_token and token_expiry and datetime.now() < token_expiry:
        return panel_token
    
    async with aiohttp.ClientSession() as session:
        async with session.post(
            f"{PANEL_URL}/api/admin/token",
            data={"username": PANEL_USERNAME, "password": PANEL_PASSWORD},
            headers={"Content-Type": "application/x-www-form-urlencoded"}
        ) as resp:
            if resp.status == 200:
                data = await resp.json()
                panel_token = data["access_token"]
                token_expiry = datetime.now() + timedelta(hours=23)
                return panel_token
            else:
                return None

async def create_panel_user(username: str, data_limit_gb: int, expire_days: int, user_limit: int = 1):
    token = await get_panel_token()
    if not token:
        return None, "خطا در اتصال به پنل"
    
    clean_username = ''.join(c for c in username if c.isalnum() or c == '_')
    if not clean_username:
        clean_username = "user_" + ''.join(random.choices(string.ascii_lowercase + string.digits, k=6))
    
    existing_user = await get_panel_user(clean_username)
    
    if existing_user:
        expire_timestamp = int((datetime.now() + timedelta(days=expire_days)).timestamp())
        data_limit_bytes = data_limit_gb * 1024 * 1024 * 1024 if data_limit_gb > 0 else 0
        
        update_payload = {
            "expire": expire_timestamp,
            "data_limit": data_limit_bytes,
            "status": "active"
        }
        
        async with aiohttp.ClientSession() as session:
            async with session.put(
                f"{PANEL_URL}/api/user/{clean_username}",
                json=update_payload,
                headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
            ) as resp:
                if resp.status == 200:
                    user_data_resp = await resp.json()
                    sub_url = user_data_resp.get("subscription_url", "")
                    if sub_url:
                        return sub_url, None
                    links = user_data_resp.get("links", [])
                    if links:
                        return links[0], None
                    return f"کاربر {clean_username} ویرایش شد", None
                else:
                    error_text = await resp.text()
                    return None, f"خطا در ویرایش کاربر: {error_text}"
    
    expire_timestamp = int((datetime.now() + timedelta(days=expire_days)).timestamp())
    data_limit_bytes = data_limit_gb * 1024 * 1024 * 1024 if data_limit_gb > 0 else 0
    
    user_payload = {
        "username": clean_username,
        "proxies": {
            "vless": {"flow": "xtls-rprx-vision"},
            "vmess": {},
            "trojan": {}
        },
        "inbounds": {
            "vless": ["REALITY"],
            "vmess": ["VMESS + TCP"],
            "trojan": ["Trojan + Tcp"]
        },
        "expire": expire_timestamp,
        "data_limit": data_limit_bytes,
        "data_limit_reset_strategy": "no_reset",
        "status": "active"
    }
    
    async with aiohttp.ClientSession() as session:
        async with session.post(
            f"{PANEL_URL}/api/user",
            json=user_payload,
            headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
        ) as resp:
            if resp.status == 200:
                user_data_resp = await resp.json()
                sub_url = user_data_resp.get("subscription_url", "")
                if sub_url:
                    return sub_url, None
                links = user_data_resp.get("links", [])
                if links:
                    return links[0], None
                return f"کاربر {clean_username} ساخته شد", None
            else:
                error_text = await resp.text()
                return None, f"خطا در ساخت کاربر: {error_text}"

async def get_panel_user(username: str):
    token = await get_panel_token()
    if not token:
        return None
    
    clean_username = ''.join(c for c in username if c.isalnum() or c == '_')
    
    async with aiohttp.ClientSession() as session:
        async with session.get(
            f"{PANEL_URL}/api/user/{clean_username}",
            headers={"Authorization": f"Bearer {token}"}
        ) as resp:
            if resp.status == 200:
                return await resp.json()
            return None

async def modify_panel_user(username: str, data_limit_gb: int, expire_days: int):
    token = await get_panel_token()
    if not token:
        return None, "خطا در اتصال به پنل"
    
    clean_username = ''.join(c for c in username if c.isalnum() or c == '_')
    
    existing_user = await get_panel_user(clean_username)
    if not existing_user:
        return None, f"کاربر {clean_username} یافت نشد"
    
    current_expire = existing_user.get("expire", 0)
    if current_expire and current_expire > datetime.now().timestamp():
        new_expire = int(current_expire + (expire_days * 24 * 60 * 60))
    else:
        new_expire = int((datetime.now() + timedelta(days=expire_days)).timestamp())
    
    current_data_limit = existing_user.get("data_limit", 0)
    additional_data = data_limit_gb * 1024 * 1024 * 1024 if data_limit_gb > 0 else 0
    new_data_limit = current_data_limit + additional_data if data_limit_gb > 0 else 0
    
    update_payload = {
        "expire": new_expire,
        "data_limit": new_data_limit,
        "status": "active"
    }
    
    async with aiohttp.ClientSession() as session:
        async with session.put(
            f"{PANEL_URL}/api/user/{clean_username}",
            json=update_payload,
            headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
        ) as resp:
            if resp.status == 200:
                user_data_resp = await resp.json()
                sub_url = user_data_resp.get("subscription_url", "")
                if sub_url:
                    return sub_url, None
                links = user_data_resp.get("links", [])
                if links:
                    return links[0], None
                return f"اشتراک {clean_username} تمدید شد", None
            else:
                error_text = await resp.text()
                return None, f"خطا در تمدید: {error_text}"

async def check_users_data_and_expire():
    while True:
        try:
            await asyncio.sleep(3600)
            
            users = get_all_user_mappings()
            
            for username, telegram_id, notified_data, notified_expire in users:
                try:
                    user_info = await get_panel_user(username)
                    if not user_info:
                        continue
                    
                    data_limit = user_info.get("data_limit", 0)
                    used_traffic = user_info.get("used_traffic", 0)
                    expire = user_info.get("expire", 0)
                    
                    remaining_data_gb = 0
                    if data_limit > 0:
                        remaining_data = data_limit - used_traffic
                        remaining_data_gb = remaining_data / (1024 * 1024 * 1024)
                    
                    remaining_days = 0
                    if expire > 0:
                        remaining_seconds = expire - datetime.now().timestamp()
                        remaining_days = remaining_seconds / (24 * 60 * 60)
                    
                    if data_limit > 0 and remaining_data_gb <= 1 and remaining_data_gb > 0 and notified_data == 0:
                        await bot.send_message(
                            telegram_id,
                            f"⚠️ هشدار: حجم اشتراک شما کمتر از ۱ گیگابایت مانده!\n\n📊 حجم باقیمانده: {remaining_data_gb:.2f} گیگابایت\n\nبرای تمدید از منوی اصلی اقدام کنید."
                        )
                        update_notification_status(username, notified_data=1)
                    
                    if expire > 0 and remaining_days <= 1 and remaining_days > 0 and notified_expire == 0:
                        await bot.send_message(
                            telegram_id,
                            f"⚠️ هشدار: کمتر از ۱ روز تا پایان اشتراک شما مانده!\n\n⏱ زمان باقیمانده: {remaining_days:.1f} روز\n\nبرای تمدید از منوی اصلی اقدام کنید."
                        )
                        update_notification_status(username, notified_expire=1)
                    
                except Exception as e:
                    print(f"Error checking user {username}: {e}")
                    continue
                    
        except Exception as e:
            print(f"Error in check_users_data_and_expire: {e}")
            await asyncio.sleep(60)

@dp.message(Command("start"))
async def start(message: types.Message):
    await message.answer(
        "سلام 👋\nبه ربات فروش کانفیگ PFV2RBO خوش اومدی.\nیک گزینه رو انتخاب کن:",
        reply_markup=main_menu
    )

@dp.message(lambda m: m.text and m.text == "🧪 دریافت تست")
async def get_test(message: types.Message):
    user_id = message.from_user.id
    if user_id in test_users:
        await message.answer("❌ شما قبلاً تست دریافت کرده‌اید.")
        return
    
    await message.answer("👨‍💻 لطفاً منتظر بمانید…")
    username = message.from_user.username or message.from_user.first_name or str(user_id)
    await bot.send_message(
        ADMIN_ID,
        f"📥 درخواست تست جدید:\n👤 کاربر: @{username}\n🆔 آیدی: {user_id}\n\n✅ /approvetest\n❌ /rejecttest",
        reply_to_message_id=None
    )
    user_data[ADMIN_ID] = {"last_user": user_id, "last_username": username, "type": "test"}

@dp.message(lambda m: m.text and m.text == "💳 خرید اشتراک")
async def buy(message: types.Message):
    user_data[message.from_user.id] = {"action": "خرید"}
    await message.answer("مدت زمان اشتراک رو انتخاب کن:", reply_markup=buy_menu)

@dp.message(lambda m: m.text and m.text == "🔄 تمدید اشتراک")
async def renew(message: types.Message):
    user_data[message.from_user.id] = {"action": "تمدید"}
    await message.answer("مدت زمان تمدید اشتراک رو انتخاب کن:", reply_markup=buy_menu)

@dp.message(lambda m: m.text and m.text == "🔙 برگشت")
async def go_back(message: types.Message):
    await message.answer("به منوی اصلی برگشتید:", reply_markup=main_menu)

@dp.message(lambda m: m.text and m.text == "۱ ماهه")
async def select_one_month(message: types.Message):
    user_id = message.from_user.id
    if user_id in user_data:
        user_data[user_id]["duration"] = "۱ ماهه"
    else:
        user_data[user_id] = {"action": "خرید", "duration": "۱ ماهه"}
    await message.answer("حجم مورد نظرت رو انتخاب کن:", reply_markup=one_month_menu)

@dp.message(lambda m: m.text and m.text == "۱ ماهه نامحدود")
async def select_one_month_unlimited(message: types.Message):
    user_id = message.from_user.id
    if user_id in user_data:
        user_data[user_id]["duration"] = "۱ ماهه نامحدود"
    else:
        user_data[user_id] = {"action": "خرید", "duration": "۱ ماهه نامحدود"}
    await message.answer("نوع اشتراک رو انتخاب کن:", reply_markup=one_month_unlimited_menu)

@dp.message(lambda m: m.text and m.text == "۳ ماهه")
async def select_three_month(message: types.Message):
    user_id = message.from_user.id
    if user_id in user_data:
        user_data[user_id]["duration"] = "۳ ماهه"
    else:
        user_data[user_id] = {"action": "خرید", "duration": "۳ ماهه"}
    await message.answer("حجم مورد نظرت رو انتخاب کن:", reply_markup=three_month_menu)

@dp.message(lambda m: m.text and m.text in packages)
async def select_package(message: types.Message):
    user_id = message.from_user.id
    package = packages[message.text]
    
    if user_id not in user_data:
        user_data[user_id] = {"action": "خرید"}
    
    user_data[user_id]["package"] = message.text
    user_data[user_id]["volume"] = package["volume"]
    user_data[user_id]["price"] = package["price"]
    user_data[user_id]["duration"] = package["duration"]
    user_data[user_id]["data_limit_gb"] = package["data_limit_gb"]
    user_data[user_id]["expire_days"] = package["expire_days"]
    user_data[user_id]["user_limit"] = package.get("user_limit", 1)
    
    action = user_data[user_id].get("action", "خرید")
    
    payment_text = f"""
💳 اطلاعات پرداخت

📋 نوع: {action}
⏱ مدت: {package["duration"]}
📦 حجم: {package["volume"]}
💰 مبلغ: {package["price"]}

💳 شماره کارت: {CARD_NUMBER}
👤 به نام: {CARD_NAME}

پس از واریز، رسید پرداخت را ارسال کنید.
"""
    await message.answer(payment_text, reply_markup=main_menu)
    await message.answer("📸 لطفاً عکس فیش واریزی را ارسال کنید.")

@dp.message(lambda m: m.photo)
async def receive_receipt(message: types.Message):
    try:
        user_id = message.from_user.id
        data = user_data.get(user_id, {})
        
        if "package" not in data:
            await message.answer("❌ ابتدا باید یک بسته انتخاب کنید، سپس رسید ارسال کنید.")
            return
        
        await message.answer("⏳ رسید شما دریافت شد و در حال بررسی است.")
        action = data.get("action", "خرید")
        volume = data.get("volume", "نامشخص")
        price = data.get("price", "نامشخص")
        duration = data.get("duration", "نامشخص")
        data_limit_gb = data.get("data_limit_gb", 0)
        expire_days = data.get("expire_days", 30)
        username = message.from_user.username or message.from_user.first_name or str(user_id)
        
        approve_cmd = "/approve" if action == "خرید" else "/approverenew"
        
        caption = f"""📥 رسید جدید دریافت شد!

📋 نوع: {action}
⏱ مدت: {duration}
📦 حجم: {volume}
💰 مبلغ: {price}
👤 کاربر: @{username}
🆔 آیدی: {user_id}
🕒 زمان: {message.date}

✅ {approve_cmd}
❌ /reject
"""
        
        sent_msg = await bot.send_photo(
            chat_id=ADMIN_ID,
            photo=message.photo[-1].file_id,
            caption=caption
        )
        
        user_data[ADMIN_ID] = {
            "last_user": user_id,
            "last_username": username,
            "type": "receipt",
            "action": action,
            "data_limit_gb": data_limit_gb,
            "expire_days": expire_days,
            "last_message_id": sent_msg.message_id
        }
        
    except Exception as e:
        await message.answer(f"❌ مشکلی در ارسال رسید به ادمین رخ داد: {e}")

@dp.message(lambda m: m.text and m.text.startswith("/approvetest"))
async def approve_test(message: types.Message):
    if message.from_user.id != ADMIN_ID:
        return
    
    try:
        admin_data = user_data.get(ADMIN_ID, {})
        target_user_id = admin_data.get("last_user")
        username = admin_data.get("last_username", "")
        
        if not target_user_id:
            await message.answer("❌ کاربری یافت نشد.")
            return
        
        await message.answer("⏳ در حال ساخت کاربر تست...")
        
        link, error = await create_panel_user(username, data_limit_gb=1, expire_days=1)
        
        if error:
            await message.answer(f"❌ {error}")
            return
        
        clean_username = ''.join(c for c in username if c.isalnum() or c == '_')
        if clean_username:
            save_user_mapping(clean_username, int(target_user_id))
        
        await bot.send_message(int(target_user_id), f"🎁 تست شما آماده است:\n\n{link}")
        test_users.add(target_user_id)
        await message.answer(f"✅ تست ساخته و ارسال شد\n\n🔗 لینک:\n{link}")
        
    except Exception as e:
        await message.answer(f"❌ خطا: {e}")

@dp.message(lambda m: m.text and m.text.startswith("/approve") and not m.text.startswith("/approvetest") and not m.text.startswith("/approverenew"))
async def approve_purchase(message: types.Message):
    if message.from_user.id != ADMIN_ID:
        return
    
    try:
        admin_data = user_data.get(ADMIN_ID, {})
        target_user_id = admin_data.get("last_user")
        username = admin_data.get("last_username", "")
        data_limit_gb = admin_data.get("data_limit_gb", 30)
        expire_days = admin_data.get("expire_days", 30)
        
        if not target_user_id:
            await message.answer("❌ کاربری یافت نشد.")
            return
        
        await message.answer("⏳ در حال ساخت کاربر...")
        
        link, error = await create_panel_user(username, data_limit_gb=data_limit_gb, expire_days=expire_days)
        
        if error:
            await message.answer(f"❌ {error}")
            return
        
        clean_username = ''.join(c for c in username if c.isalnum() or c == '_')
        if clean_username:
            save_user_mapping(clean_username, int(target_user_id))
            reset_notification_status(clean_username)
        
        await bot.send_message(int(target_user_id), f"🎉 اشتراک شما آماده شد:\n\n{link}")
        await message.answer(f"✅ اشتراک ساخته و ارسال شد\n\n🔗 لینک:\n{link}")
        
        if target_user_id in user_data:
            del user_data[target_user_id]
        
    except Exception as e:
        await message.answer(f"❌ خطا: {e}")

@dp.message(lambda m: m.text and m.text.startswith("/approverenew"))
async def approve_renew(message: types.Message):
    if message.from_user.id != ADMIN_ID:
        return
    
    try:
        admin_data = user_data.get(ADMIN_ID, {})
        target_user_id = admin_data.get("last_user")
        username = admin_data.get("last_username", "")
        data_limit_gb = admin_data.get("data_limit_gb", 30)
        expire_days = admin_data.get("expire_days", 30)
        
        if not target_user_id:
            await message.answer("❌ کاربری یافت نشد.")
            return
        
        await message.answer("⏳ در حال تمدید اشتراک...")
        
        link, error = await modify_panel_user(username, data_limit_gb=data_limit_gb, expire_days=expire_days)
        
        if error:
            await message.answer(f"❌ {error}")
            return
        
        clean_username = ''.join(c for c in username if c.isalnum() or c == '_')
        if clean_username:
            save_user_mapping(clean_username, int(target_user_id))
            reset_notification_status(clean_username)
        
        await bot.send_message(int(target_user_id), f"🎉 اشتراک شما تمدید شد:\n\n{link}")
        await message.answer(f"✅ اشتراک تمدید و ارسال شد\n\n🔗 لینک:\n{link}")
        
        if target_user_id in user_data:
            del user_data[target_user_id]
        
    except Exception as e:
        await message.answer(f"❌ خطا: {e}")

@dp.message(lambda m: m.text and m.text.startswith("/reject"))
async def reject_request(message: types.Message):
    if message.from_user.id != ADMIN_ID:
        return
    
    try:
        admin_data = user_data.get(ADMIN_ID, {})
        target_user_id = admin_data.get("last_user")
        request_type = admin_data.get("type", "")
        
        if not target_user_id:
            await message.answer("❌ کاربری یافت نشد.")
            return
        
        if request_type == "test":
            await bot.send_message(int(target_user_id), "❌ متأسفانه درخواست تست شما رد شد.")
            await message.answer("✅ پیام رد تست ارسال شد")
        else:
            await bot.send_message(int(target_user_id), "❌ رسید تأیید نشد. لطفاً رسید معتبر ارسال کنید.")
            await message.answer("✅ پیام رد رسید ارسال شد")
        
    except Exception as e:
        await message.answer(f"❌ خطا: {e}")

@dp.message(lambda m: m.text and m.text.startswith("/rejecttest"))
async def reject_test(message: types.Message):
    if message.from_user.id != ADMIN_ID:
        return
    
    try:
        admin_data = user_data.get(ADMIN_ID, {})
        target_user_id = admin_data.get("last_user")
        
        if not target_user_id:
            await message.answer("❌ کاربری یافت نشد.")
            return
        
        await bot.send_message(int(target_user_id), "❌ متأسفانه درخواست تست شما رد شد.")
        await message.answer("✅ پیام رد تست ارسال شد")
        
    except Exception as e:
        await message.answer(f"❌ خطا: {e}")

@dp.message(lambda m: m.text and m.text.startswith("/msg"))
async def send_custom_message(message: types.Message):
    if message.from_user.id != ADMIN_ID:
        return
    
    try:
        parts = message.text.split(" ", 1)
        admin_data = user_data.get(ADMIN_ID, {})
        target_user_id = admin_data.get("last_user")
        
        if not target_user_id:
            await message.answer("❌ کاربری یافت نشد.")
            return
        
        if len(parts) < 2:
            await message.answer("❌ لطفاً پیام را وارد کنید.\nاستفاده: /msg متن پیام")
            return
        
        text = parts[1]
        await bot.send_message(int(target_user_id), text)
        await message.answer("✅ پیام ارسال شد")
        
    except Exception as e:
        await message.answer(f"❌ خطا: {e}")

async def main():
    asyncio.create_task(check_users_data_and_expire())
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())