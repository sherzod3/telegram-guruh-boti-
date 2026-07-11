import asyncio
import logging
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command
from aiogram.types import Message, FSInputFile

import config
import database

# Loglarni sozlash
logging.basicConfig(level=logging.INFO)

# Bot va dispetcher
bot = Bot(token=config.BOT_TOKEN)
dp = Dispatcher()

async def is_admin(message: Message) -> bool:
    """Foydalanuvchi guruh admini yoki egasi ekanligini tekshiradi."""
    try:
        member = await bot.get_chat_member(message.chat.id, message.from_user.id)
        return member.status in ("administrator", "creator")
    except:
        return False

def is_apk(message: Message) -> bool:
    """Xabar .apk fayl ekanligini tekshiradi."""
    if message.document and message.document.file_name:
        if message.document.file_name.lower().endswith(".apk"):
            return True
    return False

def is_advertisement(message: Message) -> bool:
    """Xabar reklama (havola yoki forward) ekanligini tekshiradi."""
    # Forward qilingan bo'lsa
    if message.forward_origin:
        return True
    
    # Text yoki captionda link yoki mentionlar bo'lsa
    entities = message.entities or message.caption_entities or []
    for entity in entities:
        if entity.type in ("url", "text_link", "mention", "text_mention"):
            return True
            
    # Maxsus so'zlarni tekshirish (reklama so'zlari)
    text = message.text or message.caption or ""
    text_lower = text.lower()
    keywords = ["sotiladi", "xizmatlar", "xizmati"]
    for word in keywords:
        if word in text_lower:
            return True
            
    return False

@dp.message(Command("start"))
async def cmd_start(message: Message):
    await message.answer("Assalomu alaykum! Men guruhni nazorat qiluvchi botman.\n"
                         f"Guruhga reklama (link, forward va boshqa guruhlarni eslatish) yuborish uchun {config.REQUIRED_INVITES} ta odam qo'shishingiz kerak.")

@dp.message(Command("stat"))
async def cmd_stat(message: Message):
    count = database.get_invited_count(message.from_user.id)
    await message.answer(f"Siz guruhga {count} ta odam qo'shgansiz.\n"
                         f"Reklama yuborish huquqi uchun yana {max(0, config.REQUIRED_INVITES - count)} ta odam qo'shishingiz kerak.")

@dp.message(F.new_chat_members)
async def on_user_joined(message: Message):
    # message.from_user bu yangi a'zolarni qo'shgan odam
    # message.new_chat_members esa qo'shilgan a'zolar ro'yxati
    inviter = message.from_user
    new_members = message.new_chat_members
    
    added_count = 0
    for member in new_members:
        # O'zi qo'shilganini yoki bot qo'shilganini hisoblamaslik (xohishga ko'ra)
        if member.id != inviter.id and not member.is_bot:
            added_count += 1
            
    if added_count > 0:
        database.add_invite(inviter.id, added_count)
        current_count = database.get_invited_count(inviter.id)
        
        # Odamlarga bezovta qilmasligi uchun xabarni biroz vaqtdan keyin o'chirish mumkin
        # Hozircha oddiy qoldiramiz
        msg = await message.answer(f"Rahmat, {inviter.full_name}! Siz {added_count} ta yangi a'zo qo'shdingiz.\n"
                                   f"Jami qo'shgan a'zolaringiz soni: {current_count} ta.")

@dp.message()
async def check_message(message: Message):
    # Guruhda ekanligini tekshirish
    if message.chat.type not in ("group", "supergroup"):
        return
        
    # Guruh id sini bazaga saqlaymiz (xabar yuborish uchun)
    database.add_group(message.chat.id)
        
    # Agar admin bo'lsa, hamma narsaga ruxsat (reklama ham, apk ham tashlashi mumkin)
    if await is_admin(message):
        return
        
    # APK faylni tekshirish
    if is_apk(message):
        try:
            await message.delete()
            warning_msg = await message.answer(
                f"🛑 {message.from_user.full_name}, guruhga .apk fayl tashlash taqiqlangan!"
            )
            await asyncio.sleep(10)
            await warning_msg.delete()
        except Exception as e:
            logging.error(f"Xabarni o'chirishda xatolik: {e}")
        return

    # Xabarning reklama ekanligini tekshirish
    if is_advertisement(message):
        user_id = message.from_user.id
        invited_count = database.get_invited_count(user_id)
        
        if invited_count < config.REQUIRED_INVITES:
            try:
                await message.delete()
                warning_msg = await message.answer(
                    f"🛑 Hurmatli {message.from_user.full_name}, siz guruhga reklama yoki havola yuborishingiz uchun avval kamida "
                    f"{config.REQUIRED_INVITES} ta odam qo'shishingiz kerak.\n"
                    f"Hozirda qo'shgan odamlaringiz soni: {invited_count} ta.\n\n"
                    f"Ma'lumot uchun /stat buyrug'ini yuboring."
                )
                # Ogohlantirish xabarini 10 soniyadan so'ng o'chirish (guruh toza turishi uchun)
                await asyncio.sleep(10)
                await warning_msg.delete()
            except Exception as e:
                logging.error(f"Xabarni o'chirishda xatolik (bot guruhda admin emas yoki xabar eskirgan): {e}")

async def periodic_warning():
    import os
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))
    image_path = os.path.join(BASE_DIR, 'warning.png')
    
    caption_text = (
        "🛑 <b>HURMATLI KO'LIYON AHLI!</b> 🛑\n\n"
        "GRUHGA YOKI LICHKANGIZGA KIMDIR SHUBHALI HAVOLA YOKI <b>.APK</b> FAYL YUBORSA ASLO OCHMANG!\n"
        "SIZGA BORGAN SMS KODLARNI HECH KIMGA AYTMANG!"
    )
    
    while True:
        await asyncio.sleep(7200) # 2 soat kutish (7200 soniya)
        groups = database.get_all_groups()
        for chat_id in groups:
            try:
                if os.path.exists(image_path):
                    photo = FSInputFile(image_path)
                    await bot.send_photo(chat_id=chat_id, photo=photo, caption=caption_text, parse_mode="HTML")
                else:
                    await bot.send_message(chat_id=chat_id, text=caption_text, parse_mode="HTML")
            except Exception as e:
                logging.error(f"Ogohlantirish yuborishda xatolik (chat_id: {chat_id}): {e}")

async def main():
    database.init_db()
    print("Bot ishga tushmoqda...")
    
    # Orqa fonda ogohlantirish yuboruvchi vazifani ishga tushiramiz
    asyncio.create_task(periodic_warning())
    
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
