# utils/constants.py

class MessageLimits:
    MAX_CAPTION_WITH_MEDIA = 1024
    MAX_TEXT_MESSAGE = 4096

class RetryConfig:
    MAX_RETRIES = 3
    RETRY_DELAY = 2

class AlbumConfig:
    COLLECTION_TIMEOUT = 1.5

# Шаблон підпису (footer)
FOOTER_TEMPLATE = (
    "\n\n✅ <b>Также есть и другие предложения по аренде жилья в Лондоне</b>\n\n"
    "• Только реальные объекты и честные условия 🤝\n"
    "• Сопровождение без стресса — от просмотра до ключей 🔑\n"
    "• Ответственно, надёжно, всегда на связи\n\n"
    "<b>✍️ Пишите — подберём под ваш запрос!</b>\n"
    "<a href='https://t.me/roman_move'>TELEGRAM</a> | <a href='https://wa.me/447796029457'>WhatsApp</a>\n"
    "<b>Звоните по этому номеру:</b>\n"
    "📲 +447796029457\n\n"
    "<b>💼More offers alredy here:</b>\n"
    "👉<a href='https://t.me/entire_property'><b>Entire property in London</b></a>\n"
    "👉<a href='https://t.me/london_estates'><b>Rooms in London</b></a>\n\n"
    "<a href='https://www.facebook.com/homeslond'>Facebook</a> | <a href='https://www.tiktok.com/@london_estates'>Tik-Tok</a> | <a href='https://www.instagram.com/rentfast.uk/'>Instagram</a>\n\n"
    "<b>📲 We are speaking:</b>\n"
    "        UA|ENG|RU|PL"
)