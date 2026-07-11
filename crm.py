import logging
import sqlite3
import datetime
import asyncio
import re
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, ReplyKeyboardMarkup, KeyboardButton
from telegram.ext import Application, CommandHandler, MessageHandler, CallbackQueryHandler, ContextTypes, filters
import os

# Logging sozlamalari
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# Bot tokeni (o'zingizning tokeningizni qo'ying)
BOT_TOKEN = "8363672559:AAG5RHxzcbGROVxO4BfvAzO7NodLPVNMcuM"
ADMIN_IDS = [1840817356]  # Adminlar telegram ID si ro'yxati (o'zingizning ID ni qo'ying)

# Mavjud kurslar
COURSES = {
    'matematika_kids': {
        'name': 'Matematika Kids',
        'age_range': '5-8 yosh',
        'description': 'Bolalar uchun qiziqarli matematika'
    },
    'matematika_abiturent': {
        'name': 'Matematika Abiturent',
        'age_range': '17+ yosh',
        'description': 'Abituriyentlar uchun matematika'
    },
    'mental_arifmetika': {
        'name': 'Mental Arifmetika',
        'age_range': '6-14 yosh',
        'description': 'Hisoblash tezligini oshirish'
    },
    'maxsus_maktab_matematika': {
        'name': 'Maxsus Maktablar Matematika',
        'age_range': '10-16 yosh',
        'description': 'Maxsus maktablarga tayyorgarlik'
    },
    'intiliz_tele_ielts': {
        'name': 'Ingliz tili IELTS va CEFR',
        'age_range': '12+ yosh',
        'description': 'IELTS va CEFR sertifikatiga tayyorgarlik'
    },
    'maktabga_tayyorlov': {
        'name': 'Maktabga Tayyorlov',
        'age_range': '5-6 yosh',
        'description': 'Maktabga tayyorgarlik kursi'
    },
    'frontend': {
        'name': 'Frontend Dasturlash',
        'age_range': '14+ yosh',
        'description': 'HTML, CSS, JavaScript, React'
    },
    'backend': {
        'name': 'Backend Dasturlash',
        'age_range': '14+ yosh',
        'description': 'Python, Django, SQL'
    }
}

# Ma'lumotlar bazasini yaratish
def init_db():
    conn = sqlite3.connect('users.db')
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY,
            username TEXT,
            full_name TEXT,
            age INTEGER,
            phone TEXT,
            interest TEXT,
            role TEXT DEFAULT 'user',
            registered_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS daily_promotions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            message TEXT,
            sent_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    conn.commit()
    conn.close()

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

# Barcha foydalanuvchilarni olish
def get_all_users():
    conn = sqlite3.connect('users.db')
    cursor = conn.cursor()
    cursor.execute('SELECT user_id FROM users')
    users = cursor.fetchall()
    conn.close()
    return users

# Foydalanuvchining rolini tekshirish
def is_admin(user_id):
    return user_id in ADMIN_IDS

# Yoshga mos kurslarni topish (to'g'rilangan)
def get_courses_by_age(age):
    suitable_courses = []
    for course_key, course_info in COURSES.items():
        age_range = course_info['age_range']
        # Faqat raqamlarni olish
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

# Asosiy menu
async def main_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    keyboard = [
        ["📚 Kurslar", "ℹ️ Men haqimda"],
        ["✍️ Ro'yxatdan o'tish", "📞 Admin bilan bog'lanish"]
    ]
    
    if is_admin(user_id):
        keyboard.append(["⚙️ Admin Panel", "📨 Reklama yuborish"])
    
    reply_markup = ReplyKeyboardMarkup(keyboard, resize_keyboard=True)
    await update.message.reply_text(
        "👋 Salom! Ijtimoiy Pedagogika va Talim (IPE) o'quv markaziga xush kelibsiz!\n\n"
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
    await update.message.reply_text("✍️ Ro'yxatdan o'tish jarayoni boshlanadi.\n\nIsm va familiyangizni kiriting:")

# Ro'yxatdan o'tish jarayoni
async def handle_registration(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    text = update.message.text
    step = context.user_data.get('registration_step')
    
    if step == 'full_name':
        context.user_data['full_name'] = text
        context.user_data['registration_step'] = 'age'
        await update.message.reply_text("Yoshingizni kiriting (faqat raqam):")
    
    elif step == 'age':
        try:
            age = int(text)
            context.user_data['age'] = age
            context.user_data['registration_step'] = 'phone'
            await update.message.reply_text("Telefon raqamingizni kiriting (+998XX XXX XX XX):")
        except ValueError:
            await update.message.reply_text("❌ Iltimos, faqat raqam kiriting!")
    
    elif step == 'phone':
        context.user_data['phone'] = text
        context.user_data['registration_step'] = 'interest'
        # Kurslarni tanlash uchun tugmalar
        keyboard = []
        for key, course in COURSES.items():
            keyboard.append([f"{course['name']} ({course['age_range']})"])
        reply_markup = ReplyKeyboardMarkup(keyboard, resize_keyboard=True, one_time_keyboard=True)
        await update.message.reply_text("Qaysi kursga qiziqasiz?", reply_markup=reply_markup)
    
    elif step == 'interest':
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
            await update.message.reply_text("✅ Ro'yxatdan o'tish muvaffaqiyatli yakunlandi!")
            
            if additional_courses:
                courses_text = "\n".join([f"• {COURSES[c]['name']} ({COURSES[c]['age_range']})" for c in additional_courses[:3]])
                await update.message.reply_text(
                    f"🎯 Sizning yoshingizga ({age} yosh) mos boshqa kurslarimiz ham bor:\n\n{courses_text}\n\n"
                    "Batafsil ma'lumot olish uchun 'Kurslar' tugmasini bosing."
                )
            
            await main_menu(update, context)
        else:
            await update.message.reply_text("❌ Iltimos, tugmalardan birini tanlang!")

# Kurslar ro'yxati
async def show_courses(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = "📚 *IPE o'quv markazi kurslari:*\n\n"
    for key, course in COURSES.items():
        text += f"*{course['name']}*\n"
        text += f"👶 Yoshi: {course['age_range']}\n"
        text += f"📝 {course['description']}\n\n"
    
    keyboard = []
    for key, course in COURSES.items():
        keyboard.append([InlineKeyboardButton(course['name'], callback_data=f"course_{key}")])
    
    reply_markup = InlineKeyboardMarkup(keyboard)
    await update.message.reply_text(text, reply_markup=reply_markup, parse_mode='Markdown')

# Kurs haqida batafsil
async def course_detail(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    
    course_key = query.data.replace('course_', '')
    course = COURSES.get(course_key)
    
    if course:
        text = f"📖 *{course['name']}*\n\n"
        text += f"👶 Yoshi: {course['age_range']}\n"
        text += f"📝 {course['description']}\n\n"
        text += "📞 Batafsil ma'lumot uchun: +998 55 588 50 00"
        await query.edit_message_text(text, parse_mode='Markdown')

# Admin panel
async def admin_panel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    if not is_admin(user_id):
        await update.message.reply_text("❌ Siz admin emassiz!")
        return
    
    keyboard = [
        ["📊 Foydalanuvchilar statistikasi"],
        ["📨 Reklama yuborish", "📋 Barcha foydalanuvchilar"],
        ["🔙 Orqaga"]
    ]
    reply_markup = ReplyKeyboardMarkup(keyboard, resize_keyboard=True)
    await update.message.reply_text("⚙️ Admin panel", reply_markup=reply_markup)

# Foydalanuvchilar statistikasi
async def user_stats(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    if not is_admin(user_id):
        return
    
    conn = sqlite3.connect('users.db')
    cursor = conn.cursor()
    cursor.execute('SELECT COUNT(*) FROM users')
    total = cursor.fetchone()[0]
    cursor.execute('SELECT interest, COUNT(*) FROM users GROUP BY interest')
    stats = cursor.fetchall()
    conn.close()
    
    text = f"📊 Statistika\n\nJami foydalanuvchilar: {total}\n\n"
    text += "Kurslar boyicha:\n"
    for interest, count in stats:
        course_name = COURSES.get(interest, {}).get('name', interest)
        text += f"• {course_name}: {count} ta\n"
    
    await update.message.reply_text(text)

# Barcha foydalanuvchilarni ko'rsatish
async def list_users(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    if not is_admin(user_id):
        return
    
    conn = sqlite3.connect('users.db')
    cursor = conn.cursor()
    cursor.execute('SELECT user_id, username, full_name, age, phone, interest FROM users')
    users = cursor.fetchall()
    conn.close()
    
    if not users:
        await update.message.reply_text("📋 Hozircha foydalanuvchilar yo'q")
        return
    
    text = "📋 Barcha foydalanuvchilar:\n\n"
    for user in users:
        course_name = COURSES.get(user[5], {}).get('name', user[5])
        text += f"• {user[2]} (@{user[1]})\n"
        text += f"  Yoshi: {user[3]}, Telefon: {user[4]}\n"
        text += f"  Kurs: {course_name}\n\n"
    
    # Agar xabar juda uzun bo'lsa, qisqartirish
    if len(text) > 4000:
        text = text[:4000] + "\n\n... va boshqalar"
    
    await update.message.reply_text(text)

# Reklama yuborish
async def send_promotion(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    if not is_admin(user_id):
        return
    
    context.user_data['promotion_mode'] = True
    await update.message.reply_text(
        "📨 Reklama xabarini kiriting.\n"
        "Bu xabar barcha foydalanuvchilarga yuboriladi.\n\n"
        "Bekor qilish uchun /cancel deb yozing"
    )

# Reklamani yuborish
async def handle_promotion(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    if not is_admin(user_id) or not context.user_data.get('promotion_mode'):
        return
    
    message = update.message.text
    users = get_all_users()
    
    sent_count = 0
    for user in users:
        try:
            await context.bot.send_message(
                chat_id=user[0],
                text=f"📢 IPE o'quv markazi\n\n{message}"
            )
            sent_count += 1
            await asyncio.sleep(0.1)  # API limitdan o'tmaslik uchun
        except Exception as e:
            logger.error(f"Xabar yuborilmadi: {e}")
    
    context.user_data['promotion_mode'] = False
    await update.message.reply_text(f"✅ Reklama {sent_count} ta foydalanuvchiga yuborildi!")

# Bekor qilish
async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data.clear()
    await update.message.reply_text("❌ Amal bekor qilindi!")
    await main_menu(update, context)

# Admin bilan bog'lanish (to'g'rilangan)
async def contact_admin(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "📞 IPE o'quv markazi bilan bog'lanish\n\n"
        "📱 Telefon: +998 55 588 50 00\n"
        "📧 Email: ipeschool@gmail.com\n"
        "📍 Manzil: Toshkent shahar Bektemir Tumani Vodnik dahasi 107 \n\n"
        "💬 Admin bilan bog'lanish uchun: @Ipeschool44 "
    )

# Foydalanuvchi haqida
async def about_me(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    conn = sqlite3.connect('users.db')
    cursor = conn.cursor()
    cursor.execute('SELECT full_name, age, phone, interest FROM users WHERE user_id = ?', (user_id,))
    user_data = cursor.fetchone()
    conn.close()
    
    if user_data:
        course_name = COURSES.get(user_data[3], {}).get('name', 'Royxatdan otmagan')
        text = f"👤 Sizning ma'lumotlaringiz\n\n"
        text += f"Ism: {user_data[0]}\n"
        text += f"Yosh: {user_data[1]}\n"
        text += f"Telefon: {user_data[2]}\n"
        text += f"Qiziqish: {course_name}"
        await update.message.reply_text(text)
    else:
        await update.message.reply_text("⚠️ Siz hali ro'yxatdan o'tmagansiz. Iltimos, ro'yxatdan o'ting!")

# Xabarlarni qayta ishlash
async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    text = update.message.text
    
    # Ro'yxatdan o'tish jarayonida
    if context.user_data.get('registration_step'):
        await handle_registration(update, context)
        return
    
    # Reklama yuborish rejimida
    if context.user_data.get('promotion_mode'):
        await handle_promotion(update, context)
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
    elif text == "⚙️ Admin Panel" and is_admin(user_id):
        await admin_panel(update, context)
    elif text == "📊 Foydalanuvchilar statistikasi" and is_admin(user_id):
        await user_stats(update, context)
    elif text == "📋 Barcha foydalanuvchilar" and is_admin(user_id):
        await list_users(update, context)
    elif text == "📨 Reklama yuborish" and is_admin(user_id):
        await send_promotion(update, context)
    elif text == "🔙 Orqaga":
        await main_menu(update, context)
    else:
        await update.message.reply_text("❌ Tushunarsiz buyruq. Iltimos, tugmalardan foydalaning!")

# Har kuni reklama yuborish funksiyasi
async def daily_promotion(context: ContextTypes.DEFAULT_TYPE):
    users = get_all_users()
    message = (
        "🌟 IPE o'quv markazidan yangiliklar!\n\n"
        "🎓 Yangi kurslarimizga ro'yxatdan o'ting!\n"
        "📚 Matematika, Ingliz tili, Dasturlash va boshqa yo'nalishlar\n"
        "👶 Har yoshga mos kurslarimiz mavjud\n\n"
        "📞 Batafsil: +998 55 588 50 00\n"
        "📍 Manzil: Toshkent shahar Bektemir Tumani Vodnik dahasi 107"
    )
    
    sent_count = 0
    for user in users:
        try:
            await context.bot.send_message(
                chat_id=user[0],
                text=message
            )
            sent_count += 1
            await asyncio.sleep(0.1)
        except Exception as e:
            logger.error(f"Daily promotion error: {e}")
    
    logger.info(f"Daily promotion sent to {sent_count} users")

# /start komandasi
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    # Foydalanuvchini bazaga saqlash (to'liq ma'lumotsiz)
    save_user(user.id, user.username, user.full_name or "Noma'lum")
    await main_menu(update, context)

# /help komandasi
async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "🤖 Yordam\n\n"
        "Botdan foydalanish bo'yicha qo'llanma:\n\n"
        "1. ✍️ Ro'yxatdan o'tish - o'zingiz haqingizda ma'lumot kiriting\n"
        "2. 📚 Kurslar - barcha kurslarimiz haqida bilib oling\n"
        "3. ℹ️ Men haqimda - o'z ma'lumotlaringizni ko'ring\n"
        "4. 📞 Admin bilan bog'lanish - biz bilan aloqaga chiqing\n\n"
        "Adminlar uchun:\n"
        "• ⚙️ Admin Panel - boshqaruv paneli\n"
        "• 📨 Reklama yuborish - barcha foydalanuvchilarga xabar yuborish"
    )

def main():
    # Ma'lumotlar bazasini ishga tushirish
    init_db()
    
    # Botni yaratish
    application = Application.builder().token(BOT_TOKEN).build()
    
    # Komandalar
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("help", help_command))
    application.add_handler(CommandHandler("cancel", cancel))
    
    # Xabarlar
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    
    # Callback query (kurslar haqida)
    application.add_handler(CallbackQueryHandler(course_detail, pattern="course_"))
    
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