import logging
import sqlite3
import asyncio
from datetime import datetime
import random

from aiogram import Bot, Dispatcher, types
from aiogram.types import (
    InlineKeyboardMarkup, InlineKeyboardButton, 
    ReplyKeyboardMarkup, KeyboardButton,
    ReplyKeyboardRemove
)
from aiogram.filters import Command, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.client.default import DefaultBotProperties

# ==================== KONFIGURATSIYA ====================
TOKEN = "8694578809:AAHv5TpG1hzxlYkOAgg191mt_kbSNdMAIJM"  # Bot tokeningizni qo'ying
ADMIN_ID = 1840817356  # Sizning Telegram IDingiz

# ==================== MA'LUMOTLAR BAZASI ====================
DB_NAME = "belissimo.db"

def init_db():
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    
    c.execute('''CREATE TABLE IF NOT EXISTS users (
        user_id INTEGER PRIMARY KEY,
        username TEXT,
        first_name TEXT,
        phone TEXT,
        address TEXT,
        registered_at TEXT
    )''')
    
    c.execute('''CREATE TABLE IF NOT EXISTS orders (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        items TEXT,
        total INTEGER,
        status TEXT DEFAULT 'new',
        created_at TEXT
    )''')
    
    c.execute('''CREATE TABLE IF NOT EXISTS subscriptions (
        user_id INTEGER PRIMARY KEY,
        subscribed INTEGER DEFAULT 1
    )''')
    
    c.execute('''CREATE TABLE IF NOT EXISTS cart (
        user_id INTEGER,
        product_id TEXT,
        quantity INTEGER,
        PRIMARY KEY (user_id, product_id)
    )''')
    
    conn.commit()
    conn.close()

def add_user(user_id, username, first_name):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute('''INSERT OR IGNORE INTO users (user_id, username, first_name, registered_at)
                 VALUES (?, ?, ?, ?)''', 
              (user_id, username, first_name, datetime.now().isoformat()))
    c.execute('''INSERT OR IGNORE INTO subscriptions (user_id) VALUES (?)''', (user_id,))
    conn.commit()
    conn.close()

def get_user(user_id):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute('SELECT * FROM users WHERE user_id = ?', (user_id,))
    result = c.fetchone()
    conn.close()
    return result

def update_user_phone(user_id, phone):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute('UPDATE users SET phone = ? WHERE user_id = ?', (phone, user_id))
    conn.commit()
    conn.close()

def update_user_address(user_id, address):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute('UPDATE users SET address = ? WHERE user_id = ?', (address, user_id))
    conn.commit()
    conn.close()

def add_to_cart(user_id, product_id):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute('''INSERT INTO cart (user_id, product_id, quantity) 
                 VALUES (?, ?, 1) 
                 ON CONFLICT(user_id, product_id) 
                 DO UPDATE SET quantity = quantity + 1''', 
              (user_id, product_id))
    conn.commit()
    conn.close()

def get_cart(user_id):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute('SELECT product_id, quantity FROM cart WHERE user_id = ?', (user_id,))
    result = c.fetchall()
    conn.close()
    return result

def clear_cart(user_id):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute('DELETE FROM cart WHERE user_id = ?', (user_id,))
    conn.commit()
    conn.close()

def add_order(user_id, items, total):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute('''INSERT INTO orders (user_id, items, total, created_at)
                 VALUES (?, ?, ?, ?)''',
              (user_id, items, total, datetime.now().isoformat()))
    order_id = c.lastrowid
    conn.commit()
    conn.close()
    return order_id

def get_subscribers():
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute('SELECT user_id FROM subscriptions WHERE subscribed = 1')
    result = c.fetchall()
    conn.close()
    return result

def get_recent_orders(limit=10):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute('SELECT id, user_id, items, total, status, created_at FROM orders ORDER BY id DESC LIMIT ?', (limit,))
    result = c.fetchall()
    conn.close()
    return result

def get_user_count():
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute('SELECT COUNT(*) FROM users')
    result = c.fetchone()[0]
    conn.close()
    return result

def get_order_count():
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute('SELECT COUNT(*) FROM orders')
    result = c.fetchone()[0]
    conn.close()
    return result

def get_new_orders_count():
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute('SELECT COUNT(*) FROM orders WHERE status = "new"')
    result = c.fetchone()[0]
    conn.close()
    return result

def get_total_revenue():
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute('SELECT SUM(total) FROM orders')
    result = c.fetchone()[0] or 0
    conn.close()
    return result

# ==================== MAHSULOTLAR ====================
PRODUCTS = {
    "margherita": {
        "name": "🍕 Margherita",
        "price": 25000,
        "description": "Pomidor sousi, mozzarella, reyhan",
        "category": "pizza",
        "image": "https://images.unsplash.com/photo-1604068549290-dea0e4a305ca?w=300"
    },
    "pepperoni": {
        "name": "🍕 Pepperoni",
        "price": 35000,
        "description": "Pomidor sousi, mozzarella, pepperoni",
        "category": "pizza",
        "image": "https://images.unsplash.com/photo-1628840042765-356cda07504e?w=300"
    },
    "hawaiian": {
        "name": "🍕 Hawaiian",
        "price": 30000,
        "description": "Pomidor sousi, mozzarella, ananas, vetchina",
        "category": "pizza",
        "image": "https://images.unsplash.com/photo-1565299624946-b28f40a0ae38?w=300"
    },
    "four_cheese": {
        "name": "🍕 4 Pishloq",
        "price": 38000,
        "description": "Mozzarella, parmesan, gorgonzola, feta",
        "category": "pizza",
        "image": "https://images.unsplash.com/photo-1513104890138-7c749659a591?w=300"
    },
    "cola": {
        "name": "🥤 Coca-Cola",
        "price": 8000,
        "description": "0.5 l",
        "category": "drink",
        "image": "https://images.unsplash.com/photo-1581636625402-29b2a704ef13?w=300"
    },
    "fanta": {
        "name": "🥤 Fanta",
        "price": 8000,
        "description": "0.5 l",
        "category": "drink",
        "image": "https://images.unsplash.com/photo-1581636625402-29b2a704ef13?w=300"
    },
    "sprite": {
        "name": "🥤 Sprite",
        "price": 8000,
        "description": "0.5 l",
        "category": "drink",
        "image": "https://images.unsplash.com/photo-1581636625402-29b2a704ef13?w=300"
    },
    "tiramisu": {
        "name": "🍰 Tiramisu",
        "price": 15000,
        "description": "An'anaviy italyan deserti",
        "category": "dessert",
        "image": "https://images.unsplash.com/photo-1571877227200-a0d98ea607e9?w=300"
    },
    "cheesecake": {
        "name": "🍰 Cheesecake",
        "price": 16000,
        "description": "Qulupnayli cheesecake",
        "category": "dessert",
        "image": "https://images.unsplash.com/photo-1533134242443-d4fd215305ad?w=300"
    }
}

# ==================== REKLAMA MATNLARI ====================
PROMO_MESSAGES = [
    """🍕 *BELISSIMO PIZZA - MAXSUS AKSIYA!* 🍕

Bugun faqat 25 000 so'mdan boshlab pitsalar!
🎉 *Margherita* - 25 000 so'm (30% chegirma!)
🎉 *Pepperoni* - 35 000 so'm

✨ *Pitsa + Ichimlik* - 30 000 so'm

📞 Buyurtma berish uchun botga kiring: @belissimo_bot
🏠 Yetkazib berish bepul!""",

    """🎊 *BELISSIMO PIZZA - HAFTANING AKSIYASI!* 🎊

🔥 *2 ta pitsa narxiga 3 ta!*
Siz tanlagan har qanday 2 pitsa uchun 3-chisi sovg'a!

🍕 *SET MENU:*
Pitsa + Ichimlik + Desert = 45 000 so'm

🕐 Aksiya faqat bugun!
👉 @belissimo_bot""",

    """🌙 *KECHKI AKSIYA!* 🌙

Soat 20:00 dan keyin barcha pitsalarga *20% chegirma*!

🍕 Margherita - 20 000 so'm
🍕 Pepperoni - 28 000 so'm
🍕 4 Pishloq - 30 400 so'm

🥤 Ichimliklar bilan to'plam - yana 10% chegirma!

Buyurtma berish: @belissimo_bot"""
]

# ==================== HOLATLAR (FSM) ====================
class OrderStates(StatesGroup):
    waiting_for_phone = State()
    waiting_for_address = State()
    waiting_for_confirm = State()

class AdminStates(StatesGroup):
    waiting_for_broadcast = State()

# ==================== BOT VA DISPATCHER ====================
logging.basicConfig(level=logging.INFO)
storage = MemoryStorage()
bot = Bot(token=TOKEN, default=DefaultBotProperties(parse_mode="HTML"))
dp = Dispatcher(storage=storage)

# ==================== KLAVIATURALAR ====================
def main_menu():
    """Asosiy menyu klaviaturasi"""
    keyboard = ReplyKeyboardMarkup(
        keyboard=[
            [
                KeyboardButton(text="🍕 Pitsalar"),
                KeyboardButton(text="🥤 Ichimliklar"),
            ],
            [
                KeyboardButton(text="🍰 Desertlar"),
                KeyboardButton(text="🛒 Savatcha"),
            ],
            [
                KeyboardButton(text="📦 Buyurtma berish"),
                KeyboardButton(text="ℹ️ Biz haqimizda"),
            ],
            [
                KeyboardButton(text="🔔 Obuna bo'lish"),
            ]
        ],
        resize_keyboard=True
    )
    return keyboard

def admin_menu():
    """Admin menyusi klaviaturasi"""
    keyboard = ReplyKeyboardMarkup(
        keyboard=[
            [
                KeyboardButton(text="📊 Statistika"),
                KeyboardButton(text="📋 Buyurtmalar"),
            ],
            [
                KeyboardButton(text="📢 Reklama yuborish"),
                KeyboardButton(text="🔙 Asosiy menyu"),
            ]
        ],
        resize_keyboard=True
    )
    return keyboard

def product_inline(product_id):
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="➕ Savatchaga", callback_data=f"add_{product_id}"),
                InlineKeyboardButton(text="ℹ️ Batafsil", callback_data=f"info_{product_id}"),
            ],
            [
                InlineKeyboardButton(text="🔙 Orqaga", callback_data="back"),
            ]
        ]
    )
    return keyboard

def cart_inline():
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="🗑 Savatchani tozalash", callback_data="clear_cart"),
            ],
            [
                InlineKeyboardButton(text="✅ Buyurtmani tasdiqlash", callback_data="checkout"),
            ],
            [
                InlineKeyboardButton(text="🔙 Menyuga qaytish", callback_data="back"),
            ]
        ]
    )
    return keyboard

# ==================== KOMANDALAR ====================
@dp.message(Command("start"))
async def start(message: types.Message):
    user_id = message.from_user.id
    username = message.from_user.username or "No username"
    first_name = message.from_user.first_name or "User"
    
    add_user(user_id, username, first_name)
    
    welcome_text = f"""
🍕 *BELISSIMO PIZZA* 🍕

Assalomu alaykum, {first_name}! 👋

Bizning pitsaxonamizga xush kelibsiz!
Eng mazali pitsalar, ichimliklar va desertlar.

🌟 *Bugungi aksiya:* Margherita pitsa - 25 000 so'm!

Buyurtma berish uchun menyudan tanlang.
Yetkazib berish bepul! 🚀
"""
    
    await message.answer(welcome_text, reply_markup=main_menu(), parse_mode="Markdown")

@dp.message(Command("admin"))
async def admin_panel(message: types.Message):
    if message.from_user.id != ADMIN_ID:
        await message.answer("❌ Siz admin emassiz!")
        return
    
    await message.answer("👑 *Admin paneli*", parse_mode="Markdown", reply_markup=admin_menu())

@dp.message(Command("skip"))
async def skip_command(message: types.Message):
    pass

# ==================== MENYU HANDELLARI ====================
@dp.message(lambda msg: msg.text == "🍕 Pitsalar")
async def show_pizzas(message: types.Message):
    keyboard = InlineKeyboardMarkup(inline_keyboard=[])
    for pid, product in PRODUCTS.items():
        if product["category"] == "pizza":
            keyboard.inline_keyboard.append([
                InlineKeyboardButton(
                    text=f"{product['name']} - {product['price']} so'm",
                    callback_data=f"product_{pid}"
                )
            ])
    keyboard.inline_keyboard.append([InlineKeyboardButton(text="🔙 Orqaga", callback_data="back")])
    await message.answer("🍕 *Pitsalar menyusi:*", parse_mode="Markdown", reply_markup=keyboard)

@dp.message(lambda msg: msg.text == "🥤 Ichimliklar")
async def show_drinks(message: types.Message):
    keyboard = InlineKeyboardMarkup(inline_keyboard=[])
    for pid, product in PRODUCTS.items():
        if product["category"] == "drink":
            keyboard.inline_keyboard.append([
                InlineKeyboardButton(
                    text=f"{product['name']} - {product['price']} so'm",
                    callback_data=f"product_{pid}"
                )
            ])
    keyboard.inline_keyboard.append([InlineKeyboardButton(text="🔙 Orqaga", callback_data="back")])
    await message.answer("🥤 *Ichimliklar menyusi:*", parse_mode="Markdown", reply_markup=keyboard)

@dp.message(lambda msg: msg.text == "🍰 Desertlar")
async def show_desserts(message: types.Message):
    keyboard = InlineKeyboardMarkup(inline_keyboard=[])
    for pid, product in PRODUCTS.items():
        if product["category"] == "dessert":
            keyboard.inline_keyboard.append([
                InlineKeyboardButton(
                    text=f"{product['name']} - {product['price']} so'm",
                    callback_data=f"product_{pid}"
                )
            ])
    keyboard.inline_keyboard.append([InlineKeyboardButton(text="🔙 Orqaga", callback_data="back")])
    await message.answer("🍰 *Desertlar menyusi:*", parse_mode="Markdown", reply_markup=keyboard)

@dp.message(lambda msg: msg.text == "🛒 Savatcha")
async def show_cart(message: types.Message):
    user_id = message.from_user.id
    cart_items = get_cart(user_id)
    
    if not cart_items:
        await message.answer("🛒 *Savatcha bo'sh!*", parse_mode="Markdown")
        return
    
    total = 0
    text = "🛒 *Sizning savatchangiz:*\n\n"
    
    for product_id, quantity in cart_items:
        product = PRODUCTS.get(product_id)
        if product:
            subtotal = product["price"] * quantity
            total += subtotal
            text += f"{product['name']} x{quantity} = {subtotal} so'm\n"
    
    text += f"\n*Jami: {total} so'm*"
    text += "\n\nBuyurtmani tasdiqlash uchun pastdagi tugmani bosing."
    
    await message.answer(text, parse_mode="Markdown", reply_markup=cart_inline())

@dp.message(lambda msg: msg.text == "📦 Buyurtma berish")
async def start_order(message: types.Message, state: FSMContext):
    user_id = message.from_user.id
    cart_items = get_cart(user_id)
    
    if not cart_items:
        await message.answer("❌ *Savatcha bo'sh!* Iltimos, avval mahsulotlar qo'shing.", parse_mode="Markdown")
        return
    
    user = get_user(user_id)
    if user and user[3]:
        await message.answer("📱 Telefon raqamingizni kiriting:\n(yoki /skip yozing)")
        await state.set_state(OrderStates.waiting_for_phone)
    else:
        await message.answer("📱 Iltimos, telefon raqamingizni kiriting:")
        await state.set_state(OrderStates.waiting_for_phone)

@dp.message(OrderStates.waiting_for_phone)
async def process_phone(message: types.Message, state: FSMContext):
    if message.text == "/skip":
        await state.update_data(phone="Belirtilmadi")
    else:
        await state.update_data(phone=message.text)
        update_user_phone(message.from_user.id, message.text)
    
    await message.answer("🏠 Iltimos, yetkazib berish manzilingizni kiriting:")
    await state.set_state(OrderStates.waiting_for_address)

@dp.message(OrderStates.waiting_for_address)
async def process_address(message: types.Message, state: FSMContext):
    await state.update_data(address=message.text)
    update_user_address(message.from_user.id, message.text)
    
    data = await state.get_data()
    phone = data.get("phone", "Belirtilmadi")
    address = data.get("address")
    
    user_id = message.from_user.id
    cart_items = get_cart(user_id)
    
    text = "📋 *Buyurtma ma'lumotlari:*\n\n"
    text += f"📱 Telefon: {phone}\n"
    text += f"🏠 Manzil: {address}\n\n"
    
    total = 0
    text += "*Mahsulotlar:*\n"
    for product_id, quantity in cart_items:
        product = PRODUCTS.get(product_id)
        if product:
            subtotal = product["price"] * quantity
            total += subtotal
            text += f"{product['name']} x{quantity} = {subtotal} so'm\n"
    
    text += f"\n*Jami: {total} so'm*"
    text += "\n\n✅ Buyurtmani tasdiqlaysizmi?"
    
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="✅ Ha", callback_data="confirm_order"),
                InlineKeyboardButton(text="❌ Yo'q", callback_data="cancel_order"),
            ]
        ]
    )
    
    await state.update_data(total=total)
    await message.answer(text, parse_mode="Markdown", reply_markup=keyboard)
    await state.set_state(OrderStates.waiting_for_confirm)

@dp.message(lambda msg: msg.text == "ℹ️ Biz haqimizda")
async def about(message: types.Message):
    text = """
🍕 *BELISSIMO PIZZA* 🍕

Biz 2020-yildan buyon eng mazali pitsalarni tayyorlaymiz.

✅ *Bizning afzalliklarimiz:*
• Yangi va sifatli mahsulotlar
• Tez yetkazib berish (30 daqiqada)
• Doimiy aksiyalar va chegirmalar
• 100% mamnuniyat kafolati

📍 *Manzil:* Toshkent sh., Chilonzor tumani

🕐 *Ish vaqti:* 10:00 - 23:00

📞 *Aloqa:* +998 99 123 45 67

💬 Bizni @belissimo_bot orqali kuzating!
"""
    await message.answer(text, parse_mode="Markdown")

@dp.message(lambda msg: msg.text == "🔔 Obuna bo'lish")
async def subscribe(message: types.Message):
    user_id = message.from_user.id
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute('SELECT subscribed FROM subscriptions WHERE user_id = ?', (user_id,))
    result = c.fetchone()
    
    if result and result[0] == 1:
        c.execute('UPDATE subscriptions SET subscribed = 0 WHERE user_id = ?', (user_id,))
        conn.commit()
        conn.close()
        await message.answer("❌ *Obunadan chiqdingiz!* Aksiyalar haqida xabar kelmaydi.", parse_mode="Markdown")
    else:
        c.execute('UPDATE subscriptions SET subscribed = 1 WHERE user_id = ?', (user_id,))
        conn.commit()
        conn.close()
        await message.answer("✅ *Obuna bo'ldingiz!* Endi sizga aksiyalar haqida xabar keladi.", parse_mode="Markdown")

# ==================== INLINE CALLBACKLAR ====================
@dp.callback_query(lambda call: call.data.startswith("product_"))
async def show_product(call: types.CallbackQuery):
    product_id = call.data.replace("product_", "")
    product = PRODUCTS.get(product_id)
    
    if not product:
        await call.answer("Mahsulot topilmadi!")
        return
    
    text = f"""
*{product['name']}*

{product['description']}

💰 Narxi: {product['price']} so'm
📂 Kategoriya: {product['category']}
    """
    
    try:
        await call.message.delete()
        await call.message.answer_photo(
            photo=product['image'],
            caption=text,
            parse_mode="Markdown",
            reply_markup=product_inline(product_id)
        )
    except:
        await call.message.answer(text, parse_mode="Markdown", reply_markup=product_inline(product_id))
    
    await call.answer()

@dp.callback_query(lambda call: call.data.startswith("add_"))
async def add_to_cart_callback(call: types.CallbackQuery):
    product_id = call.data.replace("add_", "")
    user_id = call.from_user.id
    
    add_to_cart(user_id, product_id)
    product = PRODUCTS.get(product_id)
    
    await call.answer(f"✅ {product['name']} savatchaga qo'shildi!")
    
    cart_items = get_cart(user_id)
    total = 0
    for pid, qty in cart_items:
        if pid in PRODUCTS:
            total += PRODUCTS[pid]['price'] * qty
    await call.message.answer(f"🛒 Savatchada {len(cart_items)} ta mahsulot. Jami: {total} so'm")

@dp.callback_query(lambda call: call.data.startswith("info_"))
async def product_info(call: types.CallbackQuery):
    product_id = call.data.replace("info_", "")
    product = PRODUCTS.get(product_id)
    
    if not product:
        await call.answer("Mahsulot topilmadi!")
        return
    
    text = f"""
📋 *{product['name']}*
📝 {product['description']}
💰 {product['price']} so'm
📂 {product['category']}
    """
    
    await call.message.answer(text, parse_mode="Markdown")
    await call.answer()

@dp.callback_query(lambda call: call.data == "clear_cart")
async def clear_cart_callback(call: types.CallbackQuery):
    user_id = call.from_user.id
    clear_cart(user_id)
    await call.message.delete()
    await call.message.answer("🗑 *Savatcha tozalandi!*", parse_mode="Markdown")
    await call.answer()

@dp.callback_query(lambda call: call.data == "checkout")
async def checkout_callback(call: types.CallbackQuery):
    user_id = call.from_user.id
    cart_items = get_cart(user_id)
    
    if not cart_items:
        await call.answer("Savatcha bo'sh!")
        return
    
    user = get_user(user_id)
    if user and user[3] and user[4]:
        await call.message.answer("📋 Buyurtmani tasdiqlash uchun '📦 Buyurtma berish' tugmasini bosing.")
    else:
        await call.message.answer("📱 Iltimos, telefon raqam va manzilni kiriting:\n'📦 Buyurtma berish' tugmasini bosing")
    
    await call.answer()

@dp.callback_query(lambda call: call.data == "back")
async def back_to_menu(call: types.CallbackQuery):
    await call.message.delete()
    await call.message.answer("🏠 *Asosiy menyu*", parse_mode="Markdown", reply_markup=main_menu())
    await call.answer()

@dp.callback_query(lambda call: call.data == "confirm_order", StateFilter(OrderStates.waiting_for_confirm))
async def confirm_order(call: types.CallbackQuery, state: FSMContext):
    user_id = call.from_user.id
    data = await state.get_data()
    
    cart_items = get_cart(user_id)
    total = data.get("total", 0)
    
    items_text = ", ".join([f"{PRODUCTS.get(pid, {}).get('name', pid)} x{qty}" for pid, qty in cart_items])
    order_id = add_order(user_id, items_text, total)
    
    clear_cart(user_id)
    
    await call.message.answer(f"""
✅ *Buyurtma qabul qilindi!* 🎉

📋 Buyurtma raqami: #{order_id}
💰 Jami: {total} so'm

Tez orada operator siz bilan bog'lanadi.
Yetkazib berish vaqti: 30-45 daqiqa.

⭐ *Belissimo Pizza* tanlaganingiz uchun rahmat!
    """, parse_mode="Markdown")
    
    await bot.send_message(
        ADMIN_ID,
        f"🆕 *Yangi buyurtma!* #{order_id}\n"
        f"👤 {call.from_user.first_name}\n"
        f"📱 {data.get('phone', 'Belirtilmadi')}\n"
        f"🏠 {data.get('address', 'Belirtilmadi')}\n"
        f"📦 {items_text}\n"
        f"💰 {total} so'm",
        parse_mode="Markdown"
    )
    
    await state.clear()
    await call.answer()

@dp.callback_query(lambda call: call.data == "cancel_order", StateFilter(OrderStates.waiting_for_confirm))
async def cancel_order(call: types.CallbackQuery, state: FSMContext):
    await state.clear()
    await call.message.answer("❌ Buyurtma bekor qilindi!")
    await call.message.answer("🏠 Asosiy menyu", reply_markup=main_menu())
    await call.answer()

# ==================== ADMIN FUNKSIYALARI ====================
@dp.message(lambda msg: msg.text == "📊 Statistika" and msg.from_user.id == ADMIN_ID)
async def admin_stats(message: types.Message):
    users = get_user_count()
    orders = get_order_count()
    new_orders = get_new_orders_count()
    total_revenue = get_total_revenue()
    
    text = f"""
📊 *Statistika*

👥 Foydalanuvchilar: {users}
📦 Buyurtmalar: {orders}
🆕 Yangi buyurtmalar: {new_orders}
💰 Umumiy daromad: {total_revenue} so'm
    """
    
    await message.answer(text, parse_mode="Markdown")

@dp.message(lambda msg: msg.text == "📋 Buyurtmalar" and msg.from_user.id == ADMIN_ID)
async def admin_orders(message: types.Message):
    orders = get_recent_orders(10)
    
    if not orders:
        await message.answer("📋 *Buyurtmalar yo'q*", parse_mode="Markdown")
        return
    
    text = "📋 *So'nggi 10 ta buyurtma:*\n\n"
    for order in orders:
        text += f"#{order[0]} | {order[5][:10] if order[5] else 'N/A'}\n"
        text += f"👤 ID: {order[1]} | {order[2]}\n"
        text += f"💰 {order[3]} so'm | {order[4]}\n\n"
    
    await message.answer(text, parse_mode="Markdown")

@dp.message(lambda msg: msg.text == "📢 Reklama yuborish" and msg.from_user.id == ADMIN_ID)
async def admin_broadcast(message: types.Message, state: FSMContext):
    await message.answer("📝 *Reklama xabarini yuboring:*\n(Bekor qilish uchun /cancel)", parse_mode="Markdown")
    await state.set_state(AdminStates.waiting_for_broadcast)

@dp.message(StateFilter(AdminStates.waiting_for_broadcast))
async def process_broadcast(message: types.Message, state: FSMContext):
    if message.text == "/cancel":
        await state.clear()
        await message.answer("❌ Bekor qilindi!", reply_markup=admin_menu())
        return
    
    subscribers = get_subscribers()
    
    success = 0
    for subscriber in subscribers:
        try:
            await bot.send_message(subscriber[0], message.text, parse_mode="Markdown")
            success += 1
            await asyncio.sleep(0.1)
        except:
            pass
    
    await message.answer(f"✅ *Reklama yuborildi!*\n{success} ta foydalanuvchiga yetkazildi.", parse_mode="Markdown")
    await state.clear()

@dp.message(lambda msg: msg.text == "🔙 Asosiy menyu" and msg.from_user.id == ADMIN_ID)
async def back_from_admin(message: types.Message):
    await message.answer("🏠 *Asosiy menyu*", parse_mode="Markdown", reply_markup=main_menu())

# ==================== REKLAMA YUBORISH (AVTOMATIK) ====================
async def send_promo():
    while True:
        await asyncio.sleep(1800)
        
        subscribers = get_subscribers()
        promo = random.choice(PROMO_MESSAGES)
        
        for subscriber in subscribers:
            try:
                await bot.send_message(subscriber[0], promo, parse_mode="Markdown")
                await asyncio.sleep(0.1)
            except:
                pass

# ==================== BOTNI ISHGA TUSHIRISH ====================
async def on_startup():
    init_db()
    print("✅ Bot ishga tushdi!")
    print(f"👑 Admin ID: {ADMIN_ID}")
    print(f"📦 Mahsulotlar soni: {len(PRODUCTS)}")
    
    asyncio.create_task(send_promo())

async def main():
    await on_startup()
    await dp.start_polling(bot, skip_updates=True)

if __name__ == "__main__":
    asyncio.run(main())