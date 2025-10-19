#!/usr/bin/env python3
"""
Telegram News Digest Bot
Автоматически собирает новости из каналов, кластеризует их и создает аудио-дайджест
"""

import asyncio
import logging
import os
from datetime import datetime

from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes

from config import Config
from message_collector import MessageCollector
from news_clusterer import NewsClusterer
from digest_generator import DigestGenerator
from tts_generator import TTSGenerator

# Настройка логирования
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

class NewsDigestBot:
    def __init__(self):
        self.message_collector = MessageCollector()
        self.clusterer = NewsClusterer()
        self.digest_generator = DigestGenerator()
        self.tts_generator = TTSGenerator()
        
        # Создаем необходимые директории
        os.makedirs(Config.AUDIO_DIR, exist_ok=True)
        os.makedirs(Config.TEMP_DIR, exist_ok=True)
    
    async def cleanup(self):
        """Корректно завершает работу бота"""
        try:
            await self.message_collector.disconnect()
            logger.info("✅ Bot cleanup completed")
        except Exception as e:
            logger.error(f"❌ Error during cleanup: {e}")
    
    async def start_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Обработчик команды /start"""
        welcome_text = """
🤖 Добро пожаловать в News Digest Bot!

Этот бот поможет вам создать аудио-дайджест новостей из Telegram каналов.

📋 Как использовать:
1. Отправьте список каналов (по одному на строку)
2. Укажите дату для сбора новостей в формате ДД.ММ.ГГГГ
3. Бот соберет новости, сгруппирует их по темам и создаст аудио-дайджест

Команды:
/start - показать это сообщение
/help - справка
/status - статус обработки

Пример использования:
```
@channel1
@channel2
@channel3

15.12.2024
```
        """
        await update.message.reply_text(welcome_text)
    
    async def help_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Обработчик команды /help"""
        help_text = """
📖 Справка по использованию бота

🔹 Формат ввода:
1. Список каналов (по одному на строку, начинающиеся с @)
2. Пустая строка
3. Дата в формате ДД.ММ.ГГГГ

🔹 Пример:
```
@meduzaproject
@rbc_news
@tass_agency

15.12.2024
```

🔹 Что делает бот:
1. Собирает все сообщения из указанных каналов за указанную дату
2. Группирует похожие новости по темам
3. Создает краткий дайджест с помощью ИИ
4. Генерирует аудио-файл с зачитыванием новостей

⏱️ Время обработки: 2-5 минут в зависимости от количества новостей
        """
        await update.message.reply_text(help_text)
    
    async def status_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Обработчик команды /status"""
        await update.message.reply_text("🔄 Проверяю статус...")
        # Здесь можно добавить логику проверки статуса обработки
    
    async def handle_message(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Обработчик текстовых сообщений"""
        user_message = update.message.text
        
        try:
            # Парсим ввод пользователя
            channels, date = self._parse_user_input(user_message)
            
            if not channels or not date:
                await update.message.reply_text(
                    "❌ Неверный формат ввода. Используйте /help для справки."
                )
                return
            
            await update.message.reply_text(
                f"🔄 Начинаю обработку...\n"
                f"📺 Каналов: {len(channels)}\n"
                f"📅 Дата: {date.strftime('%d.%m.%Y')}\n"
                f"⏱️ Это займет несколько минут..."
            )
            
            # Собираем сообщения
            await update.message.reply_text("📥 Собираю сообщения из каналов...")
            messages = await self.message_collector.collect_messages(channels, date)
            
            if not messages:
                await update.message.reply_text("❌ Не удалось собрать сообщения. Проверьте правильность названий каналов.")
                return
            
            await update.message.reply_text(f"✅ Собрано {len(messages)} сообщений")
            
            # Кластеризуем новости
            await update.message.reply_text("🧠 Группирую новости по темам...")
            clusters = await self.clusterer.cluster_messages(messages)
            
            await update.message.reply_text(f"✅ Создано {len(clusters)} тематических групп")
            
            # Генерируем дайджест
            await update.message.reply_text("✍️ Создаю дайджест с помощью ИИ...")
            digest_text = await self.digest_generator.generate_digest(clusters)
            
            # Генерируем аудио
            await update.message.reply_text("🎵 Создаю аудио-файл...")
            audio_path = await self.tts_generator.generate_audio(digest_text)
            
            # Отправляем результат
            await update.message.reply_text("✅ Дайджест готов!")
            await update.message.reply_text(digest_text)
            
            # Отправляем аудио файл
            with open(audio_path, 'rb') as audio_file:
                await update.message.reply_audio(
                    audio=audio_file,
                    title=f"Новостной дайджест {date.strftime('%d.%m.%Y')}",
                    performer="News Digest Bot"
                )
            
            # Удаляем временный файл
            os.remove(audio_path)
            
        except Exception as e:
            logger.error(f"Error processing message: {e}")
            await update.message.reply_text(f"❌ Произошла ошибка: {str(e)}")
    
    def _parse_user_input(self, text: str):
        """Парсит ввод пользователя для извлечения каналов и даты"""
        lines = [line.strip() for line in text.split('\n') if line.strip()]
        
        channels = []
        date = None
        
        for line in lines:
            if line.startswith('@'):
                channels.append(line)
            elif '.' in line and len(line.split('.')) == 3:
                try:
                    date = datetime.strptime(line, '%d.%m.%Y').date()
                except ValueError:
                    pass
        
        return channels, date

async def main():
    """Основная функция"""
    # Проверяем конфигурацию
    try:
        Config.validate()
    except ValueError as e:
        logger.error(f"Configuration error: {e}")
        return
    
    # Создаем экземпляр бота
    bot = NewsDigestBot()
    
    # Создаем приложение
    application = Application.builder().token(Config.TELEGRAM_BOT_TOKEN).build()
    
    # Добавляем обработчики
    application.add_handler(CommandHandler("start", bot.start_command))
    application.add_handler(CommandHandler("help", bot.help_command))
    application.add_handler(CommandHandler("status", bot.status_command))
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, bot.handle_message))
    
    # Запускаем бота
    logger.info("Starting News Digest Bot...")
    await application.run_polling()

if __name__ == '__main__':
    asyncio.run(main())
