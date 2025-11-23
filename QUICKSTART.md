# 🚀 Быстрый запуск

## 📋 Требования

- Python 3.8 или новее
- API ключи (см. ниже)

## 🔑 Получение API ключей

1. **Telegram Bot Token**: получите у [@BotFather](https://t.me/BotFather) в Telegram
2. **Telegram API**: получите на [https://my.telegram.org](https://my.telegram.org)
   - Зайдите в "API development tools"
   - Создайте приложение, получите `api_id` и `api_hash`
3. **OpenRouter API Key**: получите на [https://openrouter.ai](https://openrouter.ai)
   - Зарегистрируйтесь и создайте API ключ

## 🍎 macOS

### 1. Установка зависимостей

```bash
pip3 install -r requirements.txt
```

### 2. Настройка

```bash
cp env.example .env
```

Откройте `.env` в текстовом редакторе и заполните ваши ключи.

### 3. Авторизация Telegram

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

Введите номер телефона и код подтверждения из Telegram.

### 4. Запуск бота

```bash
python3 main.py
```

## 🪟 Windows

### 1. Установка зависимостей

Откройте PowerShell или Command Prompt в папке проекта:

```powershell
pip install -r requirements.txt
```

### 2. Настройка

```powershell
copy env.example .env
```

Откройте `.env` в Блокноте или любом текстовом редакторе и заполните ваши ключи.

### 3. Авторизация Telegram

Создайте файл `auth.py`:

```python
import asyncio
from telethon import TelegramClient
from config import Config

async def auth():
    client = TelegramClient('news_collector', Config.TELEGRAM_API_ID, Config.TELEGRAM_API_HASH)
    await client.start()
    print('✅ Авторизация завершена!')
    await client.disconnect()

asyncio.run(auth())
```

Запустите:

```powershell
python auth.py
```

Введите номер телефона и код подтверждения из Telegram.

### 4. Запуск бота

```powershell
python main.py
```

## 📱 Использование

1. Найдите вашего бота в Telegram
2. Отправьте `/start`
3. Добавьте каналы, отправив их названия:
   ```
   @meduzaproject
   @rbc_news
   ```
4. Создайте дайджест, отправив дату:
   ```
   23.11.2024
   ```

## ⚠️ Возможные проблемы

**Ошибка "Missing required environment variables"**
- Проверьте, что файл `.env` существует и заполнен

**Ошибка "Требуется авторизация в Telegram"**
- Выполните шаг 3 (Авторизация Telegram)

**Ошибка "Не удалось собрать сообщения"**
- Проверьте, что вы подписаны на указанные каналы
- Убедитесь, что каналы публичные
- Попробуйте другую дату

## 🛑 Остановка бота

Нажмите `Ctrl+C` в терминале.

