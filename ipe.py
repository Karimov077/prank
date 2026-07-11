import logging
import sqlite3
import datetime
import asyncio
import re
import random
import os
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, ReplyKeyboardMarkup, KeyboardButton, BotCommand
from telegram.ext import Application, CommandHandler, MessageHandler, CallbackQueryHandler, ContextTypes, filters

# Logging sozlamalari
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# Bot tokeni
BOT_TOKEN = "8363672559:AAG5RHxzcbGROVxO4BfvAzO7NodLPVNMcuM"
ADMIN_IDS = [1840817356]  # O'zingizning ID ni qo'ying

# Mavjud kurslar (batafsil ma'lumotlar bilan)
COURSES = {
    'matematika_kids': {
        'name': 'Matematika Kids',
        'age_range': '5-8 yosh',
        'description': 'Bolalar uchun qiziqarli va oson matematika',
        'duration': '2 oy',
        'price': "500,000 so'm",
        'schedule': 'Dushanba-Chorshanba-Juma 15:00-16:30',
        'teacher': 'Gulnoza Abdullayeva',
        'level': "Boshlang'ich"
    },
    'matematika_abiturent': {
        'name': 'Matematika Abiturent',
        'age_range': '17+ yosh',
        'description': "Abituriyentlar uchun matematika, DTUga tayyorgarlik",
        'duration': '4 oy',
        'price': "800,000 so'm",
        'schedule': 'Seshanba-Payshanba-Shanba 17:00-19:00',
        'teacher': 'Shavkat Karimov',
        'level': "O'rta va yuqori"
    },
    'mental_arifmetika': {
        'name': 'Mental Arifmetika',
        'age_range': '6-14 yosh',
        'description': "Hisoblash tezligini oshirish, xotira va diqqatni rivojlantirish",
        'duration': '3 oy',
        'price': "450,000 so'm",
        'schedule': 'Dushanba-Chorshanba 16:00-17:30',
        'teacher': 'Dilfuza Rahimova',
        'level': "Boshlang'ich"
    },
    'maxsus_maktab_matematika': {
        'name': 'Maxsus Maktablar Matematika',
        'age_range': '10-16 yosh',
        'description': "Maxsus maktablarga (Prezident, Ixtisoslashtirilgan) tayyorgarlik",
        'duration': '6 oy',
        'price': "750,000 so'm",
        'schedule': 'Seshanba-Payshanba-Shanba 14:00-16:00',
        'teacher': 'Aziz Rahimov',
        'level': 'Yuqori'
    },
    'intiliz_tele_ielts': {
        'name': "Ingliz tili IELTS va CEFR",
        'age_range': '12+ yosh',
        'description': "IELTS va CEFR sertifikatiga tayyorgarlik, barcha darajalar",
        'duration': '5 oy',
        'price': "900,000 so'm",
        'schedule': 'Dushanba-Chorshanba-Juma 18:00-20:00',
        'teacher': 'John Doe',
        'level': "Boshlang'ichdan yuqorigacha"
    },
    'maktabga_tayyorlov': {
        'name': 'Maktabga Tayyorlov',
        'age_range': '5-6 yosh',
        'description': "Maktabga tayyorgarlik kursi (o'qish, yozish, hisoblash)",
        'duration': '4 oy',
        'price': "400,000 so'm",
        'schedule': 'Dushanba-Chorshanba-Juma 10:00-12:00',
        'teacher': "Nargiza To'xtayeva",
        'level': "Boshlang'ich"
    },
    'frontend': {
        'name': 'Frontend Dasturlash',
        'age_range': '14+ yosh',
        'description': 'HTML, CSS, JavaScript, React, Vue.js - veb dasturlash',
        'duration': '6 oy',
        'price': "1,200,000 so'm",
        'schedule': 'Seshanba-Payshanba-Shanba 17:00-19:00',
        'teacher': 'Jasur Abdullayev',
        'level': "Boshlang'ich"
    },
    'backend': {
        'name': 'Backend Dasturlash',
        'age_range': '14+ yosh',
        'description': 'Python, Django, SQL, API - server tomoni dasturlash',
        'duration': '6 oy',
        'price': "1,200,000 so'm",
        'schedule': 'Dushanba-Chorshanba-Juma 17:00-19:00',
        'teacher': 'Bobur Aliyev',
        'level': "Boshlang'ich"
    }
}

# Ma'lumotlar bazasini yaratish
def init_db():
    # Eski bazani o'chirib tashlash (agar mavjud bo'lsa)
    if os.path.exists('users.db'):
        os.remove('users.db')
        logger.info("Eski ma'lumotlar bazasi o'chirildi")
    
    conn = sqlite3.connect('users.db')
    cursor = conn.cursor()
    
    # Foydalanuvchilar jadvali
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY,
            username TEXT,
            full_name TEXT,
            age INTEGER,
            phone TEXT,
            interest TEXT,
            role TEXT DEFAULT 'user',
            registered_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            is_blocked INTEGER DEFAULT 0
        )
    ''')
    
    # Kurslar jadvali
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS courses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT,
            description TEXT,
            age_range TEXT,
            duration TEXT,
            price TEXT,
            schedule TEXT,
            teacher TEXT,
            level TEXT,
            is_active INTEGER DEFAULT 1
        )
    ''')
    
    # Ro'yxatdan o'tganlar jadvali
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS registrations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            course_id INTEGER,
            registered_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            status TEXT DEFAULT 'pending'
        )
    ''')
    
    # Reklamalar jadvali
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS promotions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            message TEXT,
            sent_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            sent_to INTEGER DEFAULT 0
        )
    ''')
    
    # Kurslarni bazaga qo'shish
    for key, course in COURSES.items():
        cursor.execute('''
            INSERT OR IGNORE INTO courses (name, description, age_range, duration, price, schedule, teacher, level)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        ''', (course['name'], course['description'], course['age_range'], 
              course['duration'], course['price'], course['schedule'], 
              course['teacher'], course['level']))
    
    conn.commit()
    conn.close()
    logger.info("Ma'lumotlar bazasi yaratildi")

# Foydalanuvchini bazaga qo'shish yoki yangilash
def save_user(user_id, username, full_name, age=None, phone=None, interest=None):
    conn = sqlite3.connect('users.db')
    cursor = conn.cursor()
    cursor.execute('''
        INSERT OR REPLACE INTO users (user_id, username, full_name, age, phone, interest)
        VALUES (?, ?, ?, ?, ?, ?)
    ''', (user_id, username, full_name, age, phone, interest))
    conn.commit()
    conn.close()

# Foydalanuvchini olish
def get_user(user_id):
    conn = sqlite3.connect('users.db')
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM users WHERE user_id = ?', (user_id,))
    user = cursor.fetchone()
    conn.close()
    return user

# Barcha foydalanuvchilarni olish
def get_all_users(only_active=True):
    conn = sqlite3.connect('users.db')
    cursor = conn.cursor()
    if only_active:
        cursor.execute('SELECT user_id, username, full_name, age, phone, interest FROM users WHERE is_blocked = 0')
    else:
        cursor.execute('SELECT user_id, username, full_name, age, phone, interest FROM users')
    users = cursor.fetchall()
    conn.close()
    return users

# Foydalanuvchi soni
def get_user_count():
    conn = sqlite3.connect('users.db')
    cursor = conn.cursor()
    cursor.execute('SELECT COUNT(*) FROM users WHERE is_blocked = 0')
    count = cursor.fetchone()[0]
    conn.close()
    return count

# Foydalanuvchini bloklash
def block_user(user_id):
    conn = sqlite3.connect('users.db')
    cursor = conn.cursor()
    cursor.execute('UPDATE users SET is_blocked = 1 WHERE user_id = ?', (user_id,))
    conn.commit()
    conn.close()

# Foydalanuvchini blokdan chiqarish
def unblock_user(user_id):
    conn = sqlite3.connect('users.db')
    cursor = conn.cursor()
    cursor.execute('UPDATE users SET is_blocked = 0 WHERE user_id = ?', (user_id,))
    conn.commit()
    conn.close()

def is_admin(user_id):
    return user_id in ADMIN_IDS

# Yoshga mos kurslarni topish
def get_courses_by_age(age):
    suitable_courses = []
    for course_key, course_info in COURSES.items():
        age_range = course_info['age_range']
        numbers = re.findall(r'\d+', age_range)
        if len(numbers) == 1:
            min_age = int(numbers[0])
            if age >= min_age:
                suitable_courses.append(course_key)
        elif len(numbers) == 2:
            min_age = int(numbers[0])
            max_age = int(numbers[1])
            if min_age <= age <= max_age:
                suitable_courses.append(course_key)
    return suitable_courses

# Bot komandalarini sozlash
async def set_bot_commands(application):
    commands = [
        BotCommand("start", "Botni ishga tushirish"),
        BotCommand("help", "Yordam olish"),
        BotCommand("menu", "Asosiy menyu"),
        BotCommand("register", "Ro'yxatdan o'tish"),
        BotCommand("courses", "Kurslar ro'yxati"),
        BotCommand("about_me", "Mening ma'lumotlarim"),
        BotCommand("contact", "Admin bilan bog'lanish"),
        BotCommand("cancel", "Amalni bekor qilish"),
    ]
    
    await application.bot.set_my_commands(commands)
    logger.info("Bot commands set successfully")

# Asosiy menu
async def main_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    keyboard = [
        ["📚 Kurslar", "ℹ️ Men haqimda"],
        ["✍️ Ro'yxatdan o'tish", "📞 Admin bilan bog'lanish"],
        ["📅 Dars jadvali", "💰 Narxlar"],
        ["⭐ Mening kurslarim", "📊 Statistika"]
    ]
    
    if is_admin(user_id):
        keyboard.append(["⚙️ Admin Panel", "📨 Reklama yuborish"])
    
    reply_markup = ReplyKeyboardMarkup(keyboard, resize_keyboard=True)
    
    # Foydalanuvchi ma'lumotlarini yangilash
    user = update.effective_user
    save_user(user_id, user.username, user.full_name or "Noma'lum")
    
    # Salomlashish xabari
    user_data = get_user(user_id)
    if user_data and user_data[3]:
        greeting = f"👋 Salom, {user_data[3]}! IPE o'quv markaziga xush kelibsiz!"
    else:
        greeting = "👋 Salom! IPE o'quv markaziga xush kelibsiz!"
    
    await update.message.reply_text(
        f"{greeting}\n\n"
        "🎯 Bizning kurslarimiz:\n"
        "• Matematika Kids (5-8 yosh)\n"
        "• Matematika Abiturent (17+ yosh)\n"
        "• Mental Arifmetika (6-14 yosh)\n"
        "• Maxsus Maktablar Matematika (10-16 yosh)\n"
        "• Ingliz tili IELTS va CEFR (12+ yosh)\n"
        "• Maktabga Tayyorlov (5-6 yosh)\n"
        "• Frontend Dasturlash (14+ yosh)\n"
        "• Backend Dasturlash (14+ yosh)\n\n"
        "📝 Iltimos, avval ro'yxatdan o'ting!",
        reply_markup=reply_markup
    )

# Ro'yxatdan o'tish boshlash
async def start_registration(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data['registration_step'] = 'full_name'
    await update.message.reply_text(
        "✍️ Ro'yxatdan o'tish jarayoni boshlanadi.\n\n"
        "📝 Ism va familiyangizni kiriting:"
    )

# Ro'yxatdan o'tish jarayoni
async def handle_registration(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    text = update.message.text
    step = context.user_data.get('registration_step')
    
    if step == 'full_name':
        context.user_data['full_name'] = text
        context.user_data['registration_step'] = 'age'
        await update.message.reply_text(
            "🎂 Yoshingizni kiriting (faqat raqam):"
        )
    
    elif step == 'age':
        try:
            age = int(text)
            if age < 4 or age > 80:
                await update.message.reply_text("❌ Iltimos, 4 dan 80 gacha bo'lgan yoshni kiriting!")
                return
            context.user_data['age'] = age
            context.user_data['registration_step'] = 'phone'
            await update.message.reply_text(
                "📱 Telefon raqamingizni kiriting (+998XX XXX XX XX):"
            )
        except ValueError:
            await update.message.reply_text("❌ Iltimos, faqat raqam kiriting!")
    
    elif step == 'phone':
        # Telefon raqamini tekshirish
        phone = re.sub(r'\s+', '', text)
        if not re.match(r'^\+?998\d{9}$', phone):
            await update.message.reply_text(
                "❌ Telefon raqam noto'g'ri formatda.\n"
                "Iltimos, +998XX XXX XX XX formatida kiriting:"
            )
            return
        context.user_data['phone'] = phone
        context.user_data['registration_step'] = 'interest'
        
        # Kurslarni tanlash uchun tugmalar
        keyboard = []
        for key, course in COURSES.items():
            keyboard.append([f"{course['name']} ({course['age_range']})"])
        keyboard.append(["🔙 Orqaga"])
        reply_markup = ReplyKeyboardMarkup(keyboard, resize_keyboard=True, one_time_keyboard=True)
        await update.message.reply_text(
            "🎯 Qaysi kursga qiziqasiz?",
            reply_markup=reply_markup
        )
    
    elif step == 'interest':
        if text == "🔙 Orqaga":
            context.user_data['registration_step'] = None
            await main_menu(update, context)
            return
        
        # Tanlangan kursni aniqlash
        selected_course = None
        for key, course in COURSES.items():
            if course['name'] in text:
                selected_course = key
                break
        
        if selected_course:
            context.user_data['interest'] = selected_course
            
            # Foydalanuvchini saqlash
            user = update.effective_user
            save_user(
                user_id,
                user.username,
                context.user_data['full_name'],
                context.user_data['age'],
                context.user_data['phone'],
                selected_course
            )
            
            # Yoshga mos boshqa kurslarni taklif qilish
            age = context.user_data['age']
            suitable_courses = get_courses_by_age(age)
            additional_courses = [c for c in suitable_courses if c != selected_course]
            
            context.user_data['registration_step'] = None
            
            # Tasdiqlash xabari
            course_name = COURSES[selected_course]['name']
            await update.message.reply_text(
                f"✅ Ro'yxatdan o'tish muvaffaqiyatli yakunlandi!\n\n"
                f"📚 Tanlangan kurs: {course_name}\n"
                f"👤 Ism: {context.user_data['full_name']}\n"
                f"🎂 Yosh: {context.user_data['age']}\n"
                f"📱 Telefon: {context.user_data['phone']}"
            )
            
            if additional_courses:
                courses_text = "\n".join([f"• {COURSES[c]['name']} ({COURSES[c]['age_range']})" for c in additional_courses[:3]])
                await update.message.reply_text(
                    f"🎯 Sizning yoshingizga ({age} yosh) mos boshqa kurslarimiz ham bor:\n\n{courses_text}\n\n"
                    "📚 Batafsil ma'lumot olish uchun 'Kurslar' tugmasini bosing."
                )
            
            # Kurs haqida batafsil ma'lumot
            await show_course_details(update, context, selected_course)
            await main_menu(update, context)
        else:
            await update.message.reply_text("❌ Iltimos, tugmalardan birini tanlang!")

# Kurs haqida batafsil ma'lumot
async def show_course_details(update: Update, context: ContextTypes.DEFAULT_TYPE, course_key=None):
    if not course_key:
        # Callback query dan olish
        query = update.callback_query
        if query:
            await query.answer()
            course_key = query.data.replace('course_', '')
        else:
            return
    
    course = COURSES.get(course_key)
    if not course:
        await update.message.reply_text("❌ Kurs topilmadi!")
        return
    
    text = f"📖 *{course['name']}*\n\n"
    text += f"📝 {course['description']}\n\n"
    text += f"👶 Yoshi: {course['age_range']}\n"
    text += f"⏱ Davomiyligi: {course['duration']}\n"
    text += f"💰 Narxi: {course['price']}\n"
    text += f"📅 Dars jadvali: {course['schedule']}\n"
    text += f"👨‍🏫 O'qituvchi: {course['teacher']}\n"
    text += f"📊 Daraja: {course['level']}\n\n"
    text += "📞 Batafsil ma'lumot uchun: +998XX XXX XX XX\n"
    text += "✍️ Ro'yxatdan o'tish uchun: /register"
    
    if update.callback_query:
        await update.callback_query.edit_message_text(text, parse_mode='Markdown')
    else:
        await update.message.reply_text(text, parse_mode='Markdown')

# Kurslar ro'yxati
async def show_courses(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = "📚 *IPE o'quv markazi kurslari:*\n\n"
    
    # Kurslarni kategoriyalar bo'yicha guruhlash
    categories = {
        "Matematika": ["matematika_kids", "matematika_abiturent", "mental_arifmetika", "maxsus_maktab_matematika"],
        "Tillar": ["intiliz_tele_ielts"],
        "Tayyorgarlik": ["maktabga_tayyorlov"],
        "Dasturlash": ["frontend", "backend"]
    }
    
    for category, keys in categories.items():
        text += f"*{category}:*\n"
        for key in keys:
            course = COURSES[key]
            text += f"  • {course['name']} - {course['age_range']}\n"
        text += "\n"
    
    # Tugmalar
    keyboard = []
    for key, course in COURSES.items():
        keyboard.append([InlineKeyboardButton(f"{course['name']} ({course['age_range']})", callback_data=f"course_{key}")])
    
    reply_markup = InlineKeyboardMarkup(keyboard)
    await update.message.reply_text(text, reply_markup=reply_markup, parse_mode='Markdown')

# Kurs haqida batafsil (callback)
async def course_detail(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await show_course_details(update, context)

# Dars jadvali
async def show_schedule(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = "📅 *IPE o'quv markazi dars jadvali:*\n\n"
    
    for key, course in COURSES.items():
        text += f"*{course['name']}*\n"
        text += f"📅 {course['schedule']}\n"
        text += f"👶 {course['age_range']}\n\n"
    
    await update.message.reply_text(text, parse_mode='Markdown')

# Narxlar
async def show_prices(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = "💰 *IPE o'quv markazi narxlar:*\n\n"
    
    for key, course in COURSES.items():
        text += f"*{course['name']}*\n"
        text += f"💵 {course['price']}\n"
        text += f"⏱ {course['duration']}\n\n"
    
    text += "\n📞 Chegirmalar va maxsus takliflar uchun: +998XX XXX XX XX"
    await update.message.reply_text(text, parse_mode='Markdown')

# Admin panel
async def admin_panel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    if not is_admin(user_id):
        await update.message.reply_text("❌ Siz admin emassiz!")
        return
    
    keyboard = [
        ["📊 Statistika", "📋 Foydalanuvchilar"],
        ["📨 Reklama", "👥 Bloklanganlar"],
        ["🔙 Orqaga"]
    ]
    reply_markup = ReplyKeyboardMarkup(keyboard, resize_keyboard=True)
    await update.message.reply_text(
        "⚙️ *Admin panel*\n\n"
        "📊 Statistika - umumiy ma'lumotlar\n"
        "📋 Foydalanuvchilar - barcha foydalanuvchilar\n"
        "📨 Reklama - reklama yuborish\n"
        "👥 Bloklanganlar - bloklangan foydalanuvchilar\n"
        "🔙 Orqaga - asosiy menyu",
        reply_markup=reply_markup,
        parse_mode='Markdown'
    )

# Statistika
async def show_stats(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    if not is_admin(user_id):
        return
    
    conn = sqlite3.connect('users.db')
    cursor = conn.cursor()
    
    # Umumiy statistika
    cursor.execute('SELECT COUNT(*) FROM users WHERE is_blocked = 0')
    total_active = cursor.fetchone()[0]
    
    cursor.execute('SELECT COUNT(*) FROM users')
    total_all = cursor.fetchone()[0]
    
    cursor.execute('SELECT COUNT(*) FROM users WHERE is_blocked = 1')
    total_blocked = cursor.fetchone()[0]
    
    cursor.execute('SELECT interest, COUNT(*) FROM users WHERE is_blocked = 0 GROUP BY interest')
    stats = cursor.fetchall()
    
    cursor.execute('SELECT COUNT(*) FROM registrations')
    total_registrations = cursor.fetchone()[0]
    
    cursor.execute('SELECT COUNT(*) FROM promotions')
    total_promotions = cursor.fetchone()[0]
    
    conn.close()
    
    text = f"📊 *IPE o'quv markazi statistikasi*\n\n"
    text += f"👥 Jami foydalanuvchilar: {total_all}\n"
    text += f"✅ Faol foydalanuvchilar: {total_active}\n"
    text += f"🚫 Bloklanganlar: {total_blocked}\n"
    text += f"📝 Ro'yxatdan o'tganlar: {total_registrations}\n"
    text += f"📨 Yuborilgan reklamalar: {total_promotions}\n\n"
    
    text += "*Kurslar bo'yicha:*\n"
    for interest, count in stats:
        course_name = COURSES.get(interest, {}).get('name', interest)
        text += f"• {course_name}: {count} ta\n"
    
    await update.message.reply_text(text, parse_mode='Markdown')

# Barcha foydalanuvchilar
async def list_users(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    if not is_admin(user_id):
        return
    
    users = get_all_users(only_active=True)
    
    if not users:
        await update.message.reply_text("📋 Hozircha foydalanuvchilar yo'q")
        return
    
    text = "📋 *Faol foydalanuvchilar:*\n\n"
    for user in users:
        course_name = COURSES.get(user[5], {}).get('name', "Ro'yxatdan o'tmagan")
        text += f"• {user[2]} (@{user[1] or 'No username'})\n"
        text += f"  🎂 {user[3] or 'N/A'} yosh, 📱 {user[4] or 'N/A'}\n"
        text += f"  📚 {course_name}\n\n"
    
    if len(text) > 4000:
        text = text[:4000] + "\n\n... va boshqalar"
    
    await update.message.reply_text(text, parse_mode='Markdown')

# Reklama yuborish
async def send_promotion(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    if not is_admin(user_id):
        return
    
    context.user_data['promotion_mode'] = True
    await update.message.reply_text(
        "📨 Reklama xabarini kiriting.\n\n"
        "📌 Bu xabar barcha faol foydalanuvchilarga yuboriladi.\n"
        "💡 Xabarga rasm, havola yoki formatlash qo'shishingiz mumkin.\n\n"
        "❌ Bekor qilish uchun /cancel"
    )

# Reklamani yuborish
async def handle_promotion(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    if not is_admin(user_id) or not context.user_data.get('promotion_mode'):
        return
    
    message = update.message.text
    users = get_all_users(only_active=True)
    
    # Yuborishdan oldin tasdiqlash
    keyboard = [
        [InlineKeyboardButton("✅ Ha, yuborish", callback_data="confirm_promotion")],
        [InlineKeyboardButton("❌ Yo'q, bekor qilish", callback_data="cancel_promotion")]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    await update.message.reply_text(
        f"⚠️ *Reklamani tasdiqlang!*\n\n"
        f"📨 Xabar: {message[:200]}...\n"
        f"👥 {len(users)} ta foydalanuvchiga yuboriladi.\n\n"
        f"📌 Tasdiqlang:",
        reply_markup=reply_markup,
        parse_mode='Markdown'
    )
    
    context.user_data['promotion_message'] = message
    context.user_data['promotion_users'] = users

# Reklamani tasdiqlash
async def confirm_promotion(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    
    if query.data == "confirm_promotion":
        message = context.user_data.get('promotion_message')
        users = context.user_data.get('promotion_users', [])
        
        sent_count = 0
        failed_count = 0
        
        await query.edit_message_text("📨 Reklama yuborilmoqda... Iltimos, kuting.")
        
        for user in users:
            try:
                await context.bot.send_message(
                    chat_id=user[0],
                    text=f"📢 *IPE o'quv markazi*\n\n{message}",
                    parse_mode='Markdown'
                )
                sent_count += 1
                await asyncio.sleep(0.05)
            except Exception as e:
                failed_count += 1
                logger.error(f"Xabar yuborilmadi: {e}")
        
        # Bazaga saqlash
        conn = sqlite3.connect('users.db')
        cursor = conn.cursor()
        cursor.execute('INSERT INTO promotions (message, sent_to) VALUES (?, ?)', (message, sent_count))
        conn.commit()
        conn.close()
        
        context.user_data['promotion_mode'] = False
        context.user_data['promotion_message'] = None
        context.user_data['promotion_users'] = None
        
        await query.edit_message_text(
            f"✅ Reklama muvaffaqiyatli yuborildi!\n\n"
            f"📨 Yuborildi: {sent_count} ta\n"
            f"❌ Yuborilmadi: {failed_count} ta"
        )
    
    elif query.data == "cancel_promotion":
        context.user_data['promotion_mode'] = False
        context.user_data['promotion_message'] = None
        context.user_data['promotion_users'] = None
        await query.edit_message_text("❌ Reklama yuborish bekor qilindi!")

# Bekor qilish
async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data.clear()
    await update.message.reply_text("❌ Amal bekor qilindi!")
    await main_menu(update, context)

# Admin bilan bog'lanish
async def contact_admin(update: Update, context: ContextTypes.DEFAULT_TYPE):
    keyboard = [
        [InlineKeyboardButton("📞 Qo'ng'iroq qilish", url="tel:+998901234567")],
        [InlineKeyboardButton("💬 Telegramda yozish", url="https://t.me/admin_username")],
        [InlineKeyboardButton("📧 Email yozish", url="mailto:info@ipe.uz")],
        [InlineKeyboardButton("📍 Manzilni ko'rish", url="https://maps.google.com/?q=Toshkent")],
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    await update.message.reply_text(
        "📞 *IPE o'quv markazi bilan bog'lanish*\n\n"
        "📱 Telefon: +99890 123 45 67\n"
        "📧 Email: info@ipe.uz\n"
        "📍 Manzil: Toshkent shahar, ...\n\n"
        "💬 Admin: @admin_username\n\n"
        "📌 Quyidagi tugmalar orqali biz bilan bog'lanishingiz mumkin:",
        reply_markup=reply_markup,
        parse_mode='Markdown'
    )

# Foydalanuvchi haqida
async def about_me(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    user_data = get_user(user_id)
    
    if user_data and user_data[3]:
        course_name = COURSES.get(user_data[5], {}).get('name', "Ro'yxatdan o'tmagan")
        text = f"👤 *Sizning ma'lumotlaringiz*\n\n"
        text += f"📝 Ism: {user_data[3]}\n"
        text += f"🎂 Yosh: {user_data[4] if user_data[4] else 'N/A'}\n"
        text += f"📱 Telefon: {user_data[5] if user_data[5] else 'N/A'}\n"
        text += f"📚 Qiziqish: {course_name}\n"
        text += f"🆔 ID: {user_data[0]}\n"
        text += f"👤 Username: @{user_data[1] or 'No username'}"
        
        await update.message.reply_text(text, parse_mode='Markdown')
    else:
        await update.message.reply_text(
            "⚠️ Siz hali ro'yxatdan o'tmagansiz.\n\n"
            "✍️ Ro'yxatdan o'tish uchun /register buyrug'ini bosing!"
        )

# Mening kurslarim
async def my_courses(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    user_data = get_user(user_id)
    
    if not user_data or not user_data[5]:
        await update.message.reply_text(
            "❌ Siz hali hech qanday kursga ro'yxatdan o'tmagansiz.\n\n"
            "📚 Ro'yxatdan o'tish uchun /register buyrug'ini bosing!"
        )
        return
    
    course_key = user_data[5]
    course = COURSES.get(course_key)
    
    if course:
        text = f"📚 *Sizning kursingiz:*\n\n"
        text += f"📖 {course['name']}\n"
        text += f"👶 {course['age_range']}\n"
        text += f"📅 {course['schedule']}\n"
        text += f"💰 {course['price']}\n"
        text += f"👨‍🏫 {course['teacher']}\n\n"
        text += "📌 Kursni o'zgartirish uchun /register buyrug'ini bosing."
        await update.message.reply_text(text, parse_mode='Markdown')
    else:
        await update.message.reply_text("❌ Kurs topilmadi!")

# Bloklangan foydalanuvchilar
async def show_blocked_users(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    if not is_admin(user_id):
        return
    
    users = get_all_users(only_active=False)
    blocked = [u for u in users if get_user(u[0]) and get_user(u[0])[7] == 1]
    
    if not blocked:
        await update.message.reply_text("📋 Bloklangan foydalanuvchilar yo'q")
        return
    
    text = "🚫 *Bloklangan foydalanuvchilar:*\n\n"
    for user in blocked:
        text += f"• {user[2]} (@{user[1] or 'No username'})\n"
        text += f"  🆔 ID: {user[0]}\n\n"
    
    await update.message.reply_text(text, parse_mode='Markdown')

# Xabarlarni qayta ishlash
async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    text = update.message.text
    
    # Ro'yxatdan o'tish jarayonida
    if context.user_data.get('registration_step'):
        await handle_registration(update, context)
        return
    
    # Menyu tugmalari
    if text == "📚 Kurslar":
        await show_courses(update, context)
    elif text == "ℹ️ Men haqimda":
        await about_me(update, context)
    elif text == "✍️ Ro'yxatdan o'tish":
        await start_registration(update, context)
    elif text == "📞 Admin bilan bog'lanish":
        await contact_admin(update, context)
    elif text == "📅 Dars jadvali":
        await show_schedule(update, context)
    elif text == "💰 Narxlar":
        await show_prices(update, context)
    elif text == "⭐ Mening kurslarim":
        await my_courses(update, context)
    elif text == "📊 Statistika" and is_admin(user_id):
        await show_stats(update, context)
    elif text == "⚙️ Admin Panel" and is_admin(user_id):
        await admin_panel(update, context)
    elif text == "📨 Reklama" and is_admin(user_id):
        await send_promotion(update, context)
    elif text == "📋 Foydalanuvchilar" and is_admin(user_id):
        await list_users(update, context)
    elif text == "👥 Bloklanganlar" and is_admin(user_id):
        await show_blocked_users(update, context)
    elif text == "🔙 Orqaga":
        await main_menu(update, context)
    else:
        await update.message.reply_text(
            "❌ Tushunarsiz buyruq.\n\n"
            "📌 Quyidagi tugmalardan foydalaning:\n"
            "• 📚 Kurslar - barcha kurslar\n"
            "• ✍️ Ro'yxatdan o'tish - ro'yxatdan o'tish\n"
            "• ℹ️ Men haqimda - shaxsiy ma'lumotlar\n"
            "• 📞 Admin bilan bog'lanish - biz bilan aloqa\n\n"
            "Yoki /help buyrug'ini bosing."
        )

# Har kuni reklama
async def daily_promotion(context: ContextTypes.DEFAULT_TYPE):
    users = get_all_users(only_active=True)
    
    # Har kuni turli xil reklama
    messages = [
        "🌟 IPE o'quv markazidan yangiliklar!\n\n🎓 Yangi kurslarimizga ro'yxatdan o'ting!\n📚 Matematika, Ingliz tili, Dasturlash va boshqa yo'nalishlar\n👶 Har yoshga mos kurslarimiz mavjud\n\n📞 Batafsil: +998XX XXX XX XX",
        "📚 IPE o'quv markazida o'qish vaqti!\n\n🎯 Nima uchun biz?\n✅ Tajribali o'qituvchilar\n✅ Qulay dars jadvali\n✅ Zamonaviy o'quv xonalari\n✅ Arzon narxlar\n\n📞 Hoziroq ro'yxatdan o'ting!",
        "🌟 Bolangizning kelajagi uchun eng yaxshi ta'lim!\n\n📚 IPE o'quv markazida:\n• Matematika Kids\n• Mental Arifmetika\n• Maktabga Tayyorlov\n\n👶 5 yoshdan boshlab!\n📞 +998XX XXX XX XX"
    ]
    
    message = random.choice(messages)
    
    sent_count = 0
    for user in users:
        try:
            await context.bot.send_message(
                chat_id=user[0],
                text=f"📢 *IPE o'quv markazi*\n\n{message}",
                parse_mode='Markdown'
            )
            sent_count += 1
            await asyncio.sleep(0.05)
        except Exception as e:
            logger.error(f"Daily promotion error: {e}")
    
    logger.info(f"Daily promotion sent to {sent_count} users")

# /start komandasi
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    save_user(user.id, user.username, user.full_name or "Noma'lum")
    
    # Adminlarga xabar
    for admin_id in ADMIN_IDS:
        try:
            await context.bot.send_message(
                chat_id=admin_id,
                text=f"👤 Yangi foydalanuvchi!\n\n"
                     f"📝 Ism: {user.full_name}\n"
                     f"🆔 ID: {user.id}\n"
                     f"👤 Username: @{user.username or 'No username'}"
            )
        except:
            pass
    
    await main_menu(update, context)

# /help komandasi
async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "🤖 *IPE o'quv markazi boti*\n\n"
        "📌 *Asosiy buyruqlar:*\n"
        "/start - Botni ishga tushirish\n"
        "/help - Yordam olish\n"
        "/menu - Asosiy menyu\n"
        "/register - Ro'yxatdan o'tish\n"
        "/courses - Kurslar ro'yxati\n"
        "/about_me - Mening ma'lumotlarim\n"
        "/contact - Admin bilan bog'lanish\n"
        "/cancel - Amalni bekor qilish\n\n"
        "📱 *Telegram botdan foydalanish:*\n"
        "1. Ro'yxatdan o'ting (/register)\n"
        "2. Kurslarni ko'ring (/courses)\n"
        "3. O'zingizga mos kursni tanlang\n"
        "4. Admin bilan bog'laning (/contact)\n\n"
        "📞 *Qo'shimcha savollar uchun:* +998XX XXX XX XX",
        parse_mode='Markdown'
    )

# /register komandasi
async def register_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await start_registration(update, context)

# /courses komandasi
async def courses_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await show_courses(update, context)

# /about_me komandasi
async def about_me_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await about_me(update, context)

# /contact komandasi
async def contact_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await contact_admin(update, context)

# /menu komandasi
async def menu_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await main_menu(update, context)

def main():
    # Ma'lumotlar bazasini ishga tushirish
    init_db()
    
    # Botni yaratish
    application = Application.builder().token(BOT_TOKEN).build()
    
    # Komandalar
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("help", help_command))
    application.add_handler(CommandHandler("menu", menu_command))
    application.add_handler(CommandHandler("register", register_command))
    application.add_handler(CommandHandler("courses", courses_command))
    application.add_handler(CommandHandler("about_me", about_me_command))
    application.add_handler(CommandHandler("contact", contact_command))
    application.add_handler(CommandHandler("cancel", cancel))
    
    # Xabarlar
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    
    # Callback query
    application.add_handler(CallbackQueryHandler(course_detail, pattern="^course_"))
    application.add_handler(CallbackQueryHandler(confirm_promotion, pattern="^(confirm|cancel)_promotion$"))
    
    # Bot komandalarini sozlash (application ishga tushgandan keyin)
    async def setup_commands(app):
        await set_bot_commands(app)
    
    application.post_init = setup_commands
    
    # Har kuni ertalab soat 9:00 da reklama yuborish
    job_queue = application.job_queue
    if job_queue:
        job_queue.run_daily(
            daily_promotion,
            time=datetime.time(hour=9, minute=0),
            days=tuple(range(7))
        )
        logger.info("Daily promotion scheduled for 9:00 AM")
    
    # Botni ishga tushirish
    logger.info("Bot ishga tushdi...")
    application.run_polling(allowed_updates=Update.ALL_TYPES)

if __name__ == '__main__':
    main()