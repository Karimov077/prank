import os
import io
import logging
import qrcode
from PIL import Image
import cv2
import numpy as np
from telegram import Update, InputFile
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes

# Bot tokenini o'zgartiring
BOT_TOKEN = "8613908974:AAHW4Q6EtoaP28nudP7rTQ7WxuNWi0C7_Oc"

# Logging sozlamalari
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# /start komandasi
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "👋 Salom! Men QR kod botiman.\n\n"
        "📸 **Rasm yuboring** - Men QR kodni o'qiyman\n"
        "✏️ **Matn yuboring** - Men QR kod yarataman\n"
        "🔗 **URL yuboring** - Men sayt uchun QR kod yarataman\n\n"
        "Yordam: /help",
        parse_mode='Markdown'
    )

# /help komandasi
async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "📚 **Qanday ishlatish:**\n\n"
        "1. **QR kod o'qish:** Rasm yuboring (jpg, png, jpeg)\n"
        "2. **QR kod yaratish:** Matn, URL yoki istalgan ma'lumot yuboring\n\n"
        "✅ Bot avtomatik ravishda siz nima yuborganingizni aniqlaydi!\n\n"
        "📝 **Misol:**\n"
        "• 'https://t.me' yozing - QR kod yaratiladi\n"
        "• QR kodli rasm yuboring - matnni o'qiyman",
        parse_mode='Markdown'
    )

# QR kodni o'qish (OpenCV bilan)
def decode_qr_code(image_bytes):
    try:
        # Rasmni numpy array ga o'tkazish
        nparr = np.frombuffer(image_bytes, np.uint8)
        img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        
        # QR kod detektori
        qr_detector = cv2.QRCodeDetector()
        data, points, _ = qr_detector.detectAndDecode(img)
        
        if data:
            return data
        else:
            return None
    except Exception as e:
        logger.error(f"QR kod o'qish xatosi: {e}")
        return None

# QR kod o'qish funksiyasi
async def read_qr_code(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        # Rasmni yuklab olish
        photo_file = await update.message.photo[-1].get_file()
        photo_bytes = await photo_file.download_as_bytearray()
        
        # QR kodni dekodlash
        result = decode_qr_code(photo_bytes)
        
        if result:
            await update.message.reply_text(
                f"✅ **QR kod topildi:**\n`{result}`",
                parse_mode='Markdown'
            )
        else:
            await update.message.reply_text("❌ QR kod topilmadi. Iltimos, boshqa rasm yuboring.")
            
    except Exception as e:
        logger.error(f"Xatolik: {e}")
        await update.message.reply_text("❌ Xatolik yuz berdi. Iltimos, qaytadan urinib ko'ring.")

# Matn yoki fayldan QR kod yaratish
async def generate_qr_code(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        # Agar fayl yuborilgan bo'lsa
        if update.message.document:
            file = await update.message.document.get_file()
            file_bytes = await file.download_as_bytearray()
            
            # Matnni o'qish
            text = file_bytes.decode('utf-8', errors='ignore')
            
        # Agar matn yuborilgan bo'lsa
        elif update.message.text:
            text = update.message.text
            
        else:
            await update.message.reply_text("❌ Iltimos, matn yoki fayl yuboring.")
            return
        
        # QR kod yaratish
        qr = qrcode.QRCode(
            version=1,
            error_correction=qrcode.constants.ERROR_CORRECT_L,
            box_size=10,
            border=4,
        )
        qr.add_data(text)
        qr.make(fit=True)
        
        # QR kodni rasmga aylantirish
        qr_image = qr.make_image(fill_color="black", back_color="white")
        
        # Rasmni bytes ga o'tkazish
        img_byte_arr = io.BytesIO()
        qr_image.save(img_byte_arr, format='PNG')
        img_byte_arr.seek(0)
        
        # QR kodni yuborish
        await update.message.reply_photo(
            photo=InputFile(img_byte_arr, filename="qr_code.png"),
            caption=f"✅ QR kod yaratildi:\n`{text[:100]}{'...' if len(text) > 100 else ''}`",
            parse_mode='Markdown'
        )
        
    except Exception as e:
        logger.error(f"Xatolik: {e}")
        await update.message.reply_text("❌ Xatolik yuz berdi. Iltimos, qaytadan urinib ko'ring.")

# Rasmni qayta ishlash (fayl yoki rasm)
async def handle_image(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        # Agar rasm sifatida yuborilgan bo'lsa
        if update.message.photo:
            await read_qr_code(update, context)
            return
            
        # Agar dokument sifatida yuborilgan bo'lsa
        elif update.message.document:
            file = update.message.document
            # Rasm formatlarini tekshirish
            if file.mime_type and file.mime_type.startswith('image/'):
                # Rasmni yuklab olish
                photo_file = await file.get_file()
                photo_bytes = await photo_file.download_as_bytearray()
                
                # QR kodni o'qish
                result = decode_qr_code(photo_bytes)
                
                if result:
                    await update.message.reply_text(
                        f"✅ **QR kod topildi:**\n`{result}`",
                        parse_mode='Markdown'
                    )
                else:
                    await update.message.reply_text("❌ QR kod topilmadi.")
            else:
                # Fayl matn sifatida qabul qilinadi
                await generate_qr_code(update, context)
                
    except Exception as e:
        logger.error(f"Xatolik: {e}")
        await update.message.reply_text("❌ Xatolik yuz berdi.")

# Asosiy funksiya
def main():
    # Bot tokenini tekshirish
    if BOT_TOKEN == "YOUR_BOT_TOKEN_HERE":
        print("❌ Iltimos, BOT_TOKEN ni o'zgartiring!")
        print("1. @BotFather ga boring")
        print("2. /newbot yoki /token buyrug'ini bering")
        print("3. Token ni oling va kodga yozing")
        return
    
    # Bot yaratish
    application = Application.builder().token(BOT_TOKEN).build()
    
    # Komandalar
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("help", help_command))
    
    # Rasm va fayl handlerlari
    application.add_handler(MessageHandler(filters.PHOTO, handle_image))
    application.add_handler(MessageHandler(filters.Document.IMAGE, handle_image))
    application.add_handler(MessageHandler(filters.Document.ALL, handle_image))
    
    # Matn handleri (QR kod yaratish)
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, generate_qr_code))
    
    # Botni ishga tushirish
    print("✅ Bot ishga tushdi...")
    application.run_polling()

if __name__ == '__main__':
    main()