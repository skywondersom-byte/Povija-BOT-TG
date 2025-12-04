# services/gemini_service.py

import google.generativeai as genai
import logging
import json
import asyncio
from typing import Optional
from functools import wraps

# Імпорти з кореня проекту
from config import settings
from models import PropertyData
# Імпорт з поточної папки (relative import)
from .cache_service import cache
# Імпорт констант
from utils.constants import RetryConfig

# Налаштування
genai.configure(api_key=settings.GEMINI_API_KEY)
model = genai.GenerativeModel(model_name="gemini-2.5-flash")

def retry_on_error(max_retries=RetryConfig.MAX_RETRIES, delay=RetryConfig.RETRY_DELAY):
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            for attempt in range(max_retries):
                try:
                    return await func(*args, **kwargs)
                except Exception as e:
                    if attempt == max_retries - 1:
                        logging.error(f"Всі спроби вичерпано для {func.__name__}: {e}")
                        raise e
                    logging.warning(f"Спроба {attempt + 1} невдала: {e}. Повтор через {delay}с...")
                    await asyncio.sleep(delay)
        return wrapper
    return decorator

@retry_on_error()
async def extract_base_data(text: str) -> Optional[PropertyData]:
    if not text:
        return None

    cached_data = cache.get(text, "base_data")
    if cached_data:
        logging.info("Використано кешовані базові дані")
        return PropertyData(**cached_data)

    prompt = f"""
    Проаналізуй текст оголошення про оренду нерухомості.
    Твоя задача — витягнути з нього ключову інформацію і повернути у форматі JSON.

    Поля для вилучення:
    1. "type": Тип нерухомості (наприклад: "2 Bedroom flat", "Single Room", "Studio").
    2. "price": Ціна. Включи ВСІ деталі (наприклад: "pcm", "+ bills", "deposit").
    3. "location": Район або адреса (наприклад: "Stratford", "Zurich House E15").

    Правила:
    - Якщо якесь поле неможливо знайти, встанови для нього значення "-".
    - Твоя відповідь має бути ТІЛЬКИ у форматі JSON.

    Текст для аналізу:
    ---
    {text}
    ---
    """
    try:
        generation_config = genai.types.GenerationConfig(response_mime_type="application/json")
        response = await model.generate_content_async(prompt, generation_config=generation_config)
        
        raw_data = json.loads(response.text)
        validated_data = PropertyData(**raw_data)
        
        cache.set(text, "base_data", validated_data.model_dump())
        return validated_data

    except Exception as e:
        logging.error(f"Помилка в extract_base_data: {e}")
        return None

async def generate_description(text: str, max_length: int) -> str | None:
    if not text or max_length <= 0:
        return ""

    cache_key_suffix = f"desc_{max_length}"
    cached_desc = cache.get(text, cache_key_suffix)
    if cached_desc and "text" in cached_desc:
        logging.info("Використано кешований опис")
        return cached_desc["text"]

    prompt = f"""
    На основе этого текста объявления об аренде, сгенерируй короткое, привлекательное маркетинговое описание на русском языке.
    
    Правила:
    - Описание должно быть профессиональным, лаконичным.
    - **САМОЕ ГЛАВНОЕ: Длина описания не должна превышать {max_length} символов.**
    - Не начинай с приветствия.
    - Верни только текст описания.

    Текст для анализа:
    ---
    {text}
    ---
    """
    try:
        response = await model.generate_content_async(prompt)
        desc_text = response.text.strip()
        logging.info(f"GEMINI (description): Довжина {len(desc_text)} (ліміт {max_length})")
        cache.set(text, cache_key_suffix, {"text": desc_text})
        return desc_text
    except Exception as e:
        logging.error(f"Помилка генерації опису: {e}", exc_info=True)
        return None