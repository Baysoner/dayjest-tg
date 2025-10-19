# 🤖 News Digest Bot

Автоматический Telegram-бот для создания аудио-дайджестов новостей из Telegram каналов с использованием машинного обучения и искусственного интеллекта.

## ✨ Возможности

- 📥 **Сбор новостей**: Автоматически собирает сообщения из Telegram каналов
- 🧠 **Кластеризация**: Группирует похожие новости по темам с помощью ML
- ✍️ **ИИ-дайджест**: Создает краткий дайджест с помощью OpenRouter API
- 🎵 **Аудио-озвучка**: Генерирует MP3 файл с зачитыванием новостей

## 🚀 Быстрый старт

### 1. Установка зависимостей
```bash
pip install -r requirements.txt
```

### 2. Настройка API ключей
Скопируйте файл `env.example` в `.env` и заполните ваши API ключи:
```bash
cp env.example .env
```

Затем отредактируйте `.env` файл:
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

### 3. Настройка авторизации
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
python3 bot_launcher.py
```

## 📱 Использование

1. Найдите вашего бота в Telegram
2. Отправьте команду `/start`
3. Отправьте список каналов и дату:

```
@rbc_news
@tass_agency
@rt_russian

19.10.2025
```

## ✅ Рабочие каналы

- @rbc_news - РБК
- @tass_agency - ТАСС
- @rt_russian - RT
- @meduza_io - Медуза
- @lentachold - Лента.ру
- @interfaxru - Интерфакс
- @rianru - РИА Новости

## 🏗️ Архитектура

- **`bot_launcher.py`** - Основной запуск бота
- **`main.py`** - Telegram-бот с обработчиками
- **`config.py`** - Конфигурация и настройки
- **`message_collector.py`** - Сбор сообщений из каналов
- **`news_clusterer.py`** - Кластеризация новостей по темам
- **`digest_generator.py`** - Генерация дайджеста с помощью ИИ
- **`tts_generator.py`** - Создание аудио-файлов

## 🛠️ Технологии

- **Python 3.8+**
- **python-telegram-bot** - Telegram Bot API
- **Telethon** - Сбор сообщений из каналов
- **Sentence Transformers** - Кластеризация новостей
- **OpenRouter API** - Генерация дайджеста
- **gTTS + pydub** - Создание аудио

## 📋 Требования

- Python 3.8+
- API ключи Telegram и OpenRouter
- Интернет-соединение

## 🎯 Результат

Бот автоматически:
1. Собирает новости из указанных каналов
2. Группирует их по темам с помощью ML
3. Создает краткий дайджест с помощью ИИ
4. Генерирует MP3 файл с озвучкой
5. Отправляет результат пользователю

**Время обработки: 2-5 минут**