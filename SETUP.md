# 🔧 Настройка News Digest Bot

## 📋 Пошаговая инструкция

### 1. Получите API ключи

#### Telegram Bot Token
1. Найдите [@BotFather](https://t.me/BotFather) в Telegram
2. Отправьте `/newbot`
3. Следуйте инструкциям
4. Скопируйте токен

#### Telegram API credentials
1. Перейдите на [https://my.telegram.org](https://my.telegram.org)
2. Войдите в аккаунт
3. Перейдите в "API development tools"
4. Создайте приложение
5. Скопируйте `api_id` и `api_hash`

#### OpenRouter API Key
1. Зарегистрируйтесь на [https://openrouter.ai](https://openrouter.ai)
2. Получите API ключ в личном кабинете

### 2. Создайте файл .env

```env
# Telegram Bot Token
TELEGRAM_BOT_TOKEN=your_bot_token_here

# Telegram API credentials
TELEGRAM_API_ID=your_api_id
TELEGRAM_API_HASH=your_api_hash

# OpenRouter LLM configuration
OPENROUTER_API_KEY=your_openrouter_api_key
OPENROUTER_MODEL=qwen/qwen-2.5-72b-instruct

# TTS Configuration
TTS_LANGUAGE=ru
TTS_SLOW=False
```

### 3. Настройте авторизацию

```bash
python3 -c "
import asyncio
from telethon import TelegramClient
from config import Config

async def auth():
    client = TelegramClient('news_collector', Config.TELEGRAM_API_ID, Config.TELEGRAM_API_HASH)
    await client.start()
    print('✅ Авторизация завершена!')
    await client.disconnect()

asyncio.run(auth())
"
```

**Введите данные при запросе:**
- Номер телефона в международном формате (+1234567890)
- Код подтверждения из SMS
- Пароль 2FA (если включен)

### 4. Запустите бота

```bash
python3 bot_launcher.py
```

## 🎯 Готово!

Теперь бот готов к использованию. Отправьте ему список каналов и дату для создания дайджеста.
