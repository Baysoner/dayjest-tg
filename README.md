# 🤖 News Digest Bot

Простой Telegram-бот для создания дайджестов новостей из Telegram каналов.

## ✨ Возможности

- 📥 Собирает новости из ваших каналов
- 🧠 Группирует похожие новости по темам
- ✍️ Создает подробный дайджест с помощью ИИ (800-1200 слов)
- 🎵 Генерирует аудио-файл для прослушивания

## 🚀 Быстрый старт

> 📖 **Для быстрого запуска на Windows или macOS см. [QUICKSTART.md](QUICKSTART.md)**

## 📋 Подробная инструкция

### 1. Установка зависимостей

```bash
pip install -r requirements.txt
```

### 2. Настройка

Скопируйте `env.example` в `.env` и заполните ваши API ключи:

```bash
cp env.example .env
```

Отредактируйте `.env`:

```env
# Telegram Bot Token (получите у @BotFather)
TELEGRAM_BOT_TOKEN=your_bot_token_here

# Telegram API credentials (получите на https://my.telegram.org)
TELEGRAM_API_ID=your_api_id
TELEGRAM_API_HASH=your_api_hash

# OpenRouter LLM configuration
OPENROUTER_API_KEY=your_openrouter_api_key
OPENROUTER_MODEL=qwen/qwen-2.5-72b-instruct

# TTS Configuration
TTS_LANGUAGE=ru
TTS_SLOW=False
```

### 3. Авторизация Telegram

Первый запуск потребует авторизации в Telegram:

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

### 4. Запуск бота

```bash
python3 main.py
```

или

```bash
python3 bot_launcher.py
```

## 📱 Использование

### Добавление каналов

Просто отправьте боту названия каналов:

```
@meduzaproject
@rbc_news
@tass_agency
```

### Просмотр каналов

```
/channels
```

### Удаление канала

```
-@название_канала
```

### Создание дайджеста

Отправьте дату в формате ДД.ММ.ГГГГ:

```
15.12.2024
```

Или используйте команду:

```
/digest
```

## 📋 Команды

- `/start` - приветствие и инструкция
- `/channels` - показать список каналов
- `/digest` - создать дайджест

## 🏗️ Структура проекта

- `main.py` - основной файл бота
- `config.py` - конфигурация
- `database.py` - работа с базой данных
- `message_collector.py` - сбор сообщений из каналов
- `news_clusterer.py` - кластеризация новостей
- `digest_generator.py` - генерация дайджеста
- `tts_generator.py` - создание аудио

## ⏱️ Время обработки

Создание дайджеста занимает 2-5 минут в зависимости от количества новостей.

## 🛠️ Технологии

- Python 3.8+
- python-telegram-bot - Telegram Bot API
- Telethon - сбор сообщений из каналов
- Sentence Transformers - кластеризация новостей
- OpenRouter API - генерация дайджеста
- gTTS - создание аудио

## 📚 Дополнительная информация

- [QUICKSTART.md](QUICKSTART.md) - краткая инструкция по запуску на Windows и macOS
