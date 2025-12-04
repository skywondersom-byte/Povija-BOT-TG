# handlers/channel_handlers.py

import asyncio
import logging
from typing import Dict, List, Union

from aiogram import Bot, F, Router
from aiogram.types import InputMediaPhoto, InputMediaVideo, Message

from config import settings
from services.gemini_service import extract_base_data, generate_description
from utils.constants import MessageLimits, AlbumConfig, FOOTER_TEMPLATE

channel_router = Router()
channel_router.channel_post.filter(F.chat.id == settings.SOURCE_CHANNEL_ID)

album_cache: Dict[str, List[Message]] = {}

async def process_post(messages: List[Message], bot: Bot, is_album: bool):
    if is_album:
        messages.sort(key=lambda x: x.message_id)
        message = messages[0]
        post_text = ""
        for m in messages:
            if m.caption:
                post_text = m.caption
                break
        logging.info(f"Обробляю альбом {message.media_group_id} ({len(messages)} медіа).")
    else:
        message = messages[0]
        post_text = message.text or message.caption
        logging.info(f"Обробляю пост {message.message_id}.")

    async def copy_original():
        if is_album:
            logging.warning(f"Пропускаю альбом {message.media_group_id}.")
        else:
            await bot.copy_message(
                chat_id=settings.TARGET_CHANNEL_ID, 
                from_chat_id=message.chat.id, 
                message_id=message.message_id
            )
            await asyncio.sleep(1)

    if not post_text:
        await copy_original()
        return

    # Крок 1: Базові дані
    base_data = await extract_base_data(post_text)
    if not base_data:
        logging.error(f"Не вдалося витягнути дані для {message.message_id}.")
        await copy_original()
        return

    # Крок 2: Розрахунок довжини
    MAX_CAPTION = MessageLimits.MAX_CAPTION_WITH_MEDIA if (message.photo or message.video) else MessageLimits.MAX_TEXT_MESSAGE

    type_line = f"🏡 <b>{base_data.type}</b>"
    location_line = f"📍 <b>{base_data.location}</b>"
    price_line = f"💰 {base_data.price}"
    
    # Використовуємо шаблон footer з constants.py
    footer = FOOTER_TEMPLATE
    
    # +8 символів на переноси рядків
    base_length = len(type_line) + len(location_line) + len(price_line) + len(footer) + 8
    available_length = MAX_CAPTION - base_length
    
    # Крок 3: Опис
    description = await generate_description(post_text, available_length) or ""

    # Крок 4: Фінальний текст
    parts = [type_line, location_line, description, price_line]
    new_caption = "\n\n".join([p for p in parts if p]) + footer

    # Надсилання
    try:
        if is_album:
            media_group = []
            for i, msg in enumerate(messages):
                cap = new_caption if i == 0 else None
                if msg.photo:
                    media_group.append(InputMediaPhoto(media=msg.photo[-1].file_id, caption=cap, parse_mode="HTML"))
                elif msg.video:
                    media_group.append(InputMediaVideo(media=msg.video.file_id, caption=cap, parse_mode="HTML"))
            await bot.send_media_group(chat_id=settings.TARGET_CHANNEL_ID, media=media_group)
        else:
            await bot.copy_message(
                chat_id=settings.TARGET_CHANNEL_ID,
                from_chat_id=message.chat.id,
                message_id=message.message_id,
                caption=new_caption,
                parse_mode="HTML",
                reply_markup=message.reply_markup
            )
        await asyncio.sleep(1)
    except Exception as e:
        logging.error(f"Помилка надсилання {message.message_id}: {e}")
        await copy_original()

@channel_router.channel_post()
async def universal_post_handler(message: Message, bot: Bot):
    if message.media_group_id:
        group_id = str(message.media_group_id)
        if group_id not in album_cache:
            album_cache[group_id] = []
        album_cache[group_id].append(message)
        await asyncio.sleep(AlbumConfig.COLLECTION_TIMEOUT) # Використовуємо константу

        if group_id in album_cache and message.message_id == album_cache[group_id][-1].message_id:
            msgs = album_cache.pop(group_id)
            await process_post(msgs, bot, is_album=True)
        return
        
    await process_post([message], bot, is_album=False)