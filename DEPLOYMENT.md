# 🚀 Инструкции по развертыванию

## 📋 Требования

- Python 3.8+
- pip
- Telegram Bot Token
- Telegram API credentials
- OpenRouter API key

## 🔧 Установка

### 1. Клонирование репозитория
```bash
git clone https://github.com/your-username/news-digest-bot.git
cd news-digest-bot
```

### 2. Установка зависимостей
```bash
pip install -r requirements.txt
```

### 3. Настройка переменных окружения
```bash
cp env.example .env
```

Отредактируйте `.env` файл:
```env
TELEGRAM_BOT_TOKEN=your_bot_token_here
TELEGRAM_API_ID=your_api_id_here
TELEGRAM_API_HASH=your_api_hash_here
OPENROUTER_API_KEY=your_openrouter_api_key_here
```

### 4. Авторизация Telegram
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

### 5. Запуск бота
```bash
python3 bot_launcher.py
```

## 🔒 Безопасность

- Никогда не коммитьте файл `.env`
- Используйте переменные окружения в продакшене
- Регулярно обновляйте API ключи

## 📊 Мониторинг

- Логи сохраняются в консоль
- Ошибки логируются автоматически
- Статус бота можно проверить командой `/status`

## 🛠️ Разработка

### Структура проекта
```
├── main.py                 # Основной бот
├── message_collector.py    # Сбор сообщений
├── news_clusterer.py       # Кластеризация
├── digest_generator.py    # Генерация дайджеста
├── tts_generator.py        # Синтез речи
├── config.py              # Конфигурация
├── bot_launcher.py        # Запуск бота
└── requirements.txt       # Зависимости
```

### Тестирование
```bash
python3 -c "
import asyncio
from message_collector import MessageCollector
from datetime import date

async def test():
    collector = MessageCollector()
    messages = await collector.collect_messages(['@rbc_news'], date.today())
    print(f'Собрано {len(messages)} сообщений')

asyncio.run(test())
"
```

## 🚀 Продакшен

### Docker (рекомендуется)
```dockerfile
FROM python:3.11-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .
CMD ["python", "bot_launcher.py"]
```

### Systemd service
```ini
[Unit]
Description=News Digest Bot
After=network.target

[Service]
Type=simple
User=bot
WorkingDirectory=/path/to/bot
ExecStart=/usr/bin/python3 bot_launcher.py
Restart=always

[Install]
WantedBy=multi-user.target
```

## 📈 Масштабирование

- Используйте Redis для кэширования
- Настройте load balancer для множественных инстансов
- Мониторьте использование API лимитов

## 🔧 Troubleshooting

### Частые проблемы

1. **Ошибка авторизации Telegram**
   - Проверьте API_ID и API_HASH
   - Удалите файл `news_collector.session` и переавторизуйтесь

2. **Ошибка OpenRouter API**
   - Проверьте API ключ
   - Убедитесь в наличии средств на аккаунте

3. **Ошибка синтеза речи**
   - Проверьте интернет-соединение
   - Убедитесь в доступности Google TTS

### Логи
```bash
# Просмотр логов
tail -f bot.log

# Очистка логов
> bot.log
```
