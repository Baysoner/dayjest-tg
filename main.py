#!/usr/bin/env python3
"""
Telegram News Digest Bot
Простой бот для создания дайджестов новостей из Telegram каналов
"""

import asyncio
import logging
import os
from datetime import datetime

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes, CallbackQueryHandler

from config import Config
from message_collector import MessageCollector
from news_clusterer import NewsClusterer
from digest_generator import DigestGenerator
from tts_generator import TTSGenerator
from database import Database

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
        self.database = Database()
        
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
        user = update.effective_user
        
        # Добавляем пользователя в базу данных
        self.database.add_user(
            user_id=user.id,
            username=user.username,
            first_name=user.first_name,
            last_name=user.last_name
        )
        
        # Проверяем, есть ли у пользователя уже каналы
        user_channels = self.database.get_user_channels(user.id)
        
        if not user_channels:
            welcome_text = f"""
👋 Привет, {user.first_name or 'друг'}!

🤖 Я создаю дайджесты новостей из Telegram каналов.

📱 Как пользоваться:

1️⃣ **Добавь каналы**
Просто отправь мне названия каналов:
```
@meduzaproject
@rbc_news
@tass_agency
```

2️⃣ **Создай дайджест**
Отправь дату в формате ДД.ММ.ГГГГ:
```
15.12.2024
```

💡 Команды:
/channels - посмотреть свои каналы
/digest - создать дайджест
            """
        else:
            channels_list = "\n".join([f"• {channel}" for channel in user_channels])
            welcome_text = f"""
👋 С возвращением, {user.first_name or 'друг'}!

📺 Твои каналы ({len(user_channels)}):
{channels_list}

🚀 Создай дайджест - просто отправь дату!
Например: 15.12.2024

💡 Команды:
/channels - управление каналами
/digest - создать дайджест
            """
        
        await update.message.reply_text(welcome_text)
    
    async def channels_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Обработчик команды /channels - показать каналы"""
        user_id = update.effective_user.id
        channels = self.database.get_user_channels(user_id)
        
        if not channels:
            text = """
📺 У тебя пока нет каналов

🎯 Как добавить:
Просто отправь названия каналов:
```
@meduzaproject
@rbc_news
```

💡 Чтобы удалить канал, отправь:
```
-@название_канала
```
            """
        else:
            channels_list = "\n".join([f"• {channel}" for channel in channels])
            text = f"""
📺 Твои каналы ({len(channels)}):

{channels_list}

🎯 Что можно сделать:
• Отправь @новый_канал - добавить
• Отправь -@канал - удалить
• Отправь дату (15.12.2024) - создать дайджест
            """
        
        await update.message.reply_text(text)
    
    async def digest_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Обработчик команды /digest - создать дайджест"""
        user_id = update.effective_user.id
        channels = self.database.get_user_channels(user_id)
        
        if not channels:
            await update.message.reply_text(
                "❌ У тебя нет каналов.\n\n"
                "🎯 Сначала добавь каналы, просто отправь:\n"
                "@название_канала"
            )
            return
        
        channels_list = "\n".join([f"• {channel}" for channel in channels])
        text = f"""
📅 Создание дайджеста

📺 Твои каналы ({len(channels)}):
{channels_list}

📅 Отправь дату в формате ДД.ММ.ГГГГ

**Примеры:**
• 15.12.2024
• 01.01.2025

⏱️ Обработка займет 2-5 минут
        """
        await update.message.reply_text(text)
    
    async def handle_message(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Обработчик текстовых сообщений"""
        user_message = update.message.text.strip()
        user_id = update.effective_user.id
        
        try:
            # Добавление канала
            if user_message.startswith('@'):
                channel_name = user_message
                if self.database.add_channel(user_id, channel_name):
                    channels = self.database.get_user_channels(user_id)
                    channels_list = "\n".join([f"• {ch}" for ch in channels])
                    await update.message.reply_text(
                        f"✅ Канал {channel_name} добавлен!\n\n"
                        f"📺 Твои каналы ({len(channels)}):\n"
                        f"{channels_list}\n\n"
                        f"💡 Теперь можешь создать дайджест - отправь дату!"
                    )
                else:
                    await update.message.reply_text(
                        f"⚠️ Канал {channel_name} уже есть в списке\n\n"
                        f"💡 Отправь дату для создания дайджеста!"
                    )
                return
            
            # Удаление канала
            elif user_message.startswith('-@'):
                channel_name = user_message[1:]  # Убираем минус
                if self.database.remove_channel(user_id, channel_name):
                    channels = self.database.get_user_channels(user_id)
                    if channels:
                        channels_list = "\n".join([f"• {ch}" for ch in channels])
                        await update.message.reply_text(
                            f"✅ Канал {channel_name} удален!\n\n"
                            f"📺 Твои каналы ({len(channels)}):\n"
                            f"{channels_list}"
                        )
                    else:
                        await update.message.reply_text(
                            f"✅ Канал {channel_name} удален!\n\n"
                            f"📺 У тебя больше нет каналов.\n"
                            f"💡 Добавь новые каналы для создания дайджестов!"
                        )
                else:
                    await update.message.reply_text(
                        f"❌ Канал {channel_name} не найден\n\n"
                        f"💡 Используй /channels чтобы посмотреть свои каналы"
                    )
                return
            
            # Создание дайджеста по дате
            elif self._is_date_format(user_message):
                await self._create_digest_by_date(update, user_message)
                return
            
            # Непонятное сообщение
            else:
                user_channels = self.database.get_user_channels(user_id)
                
                if not user_channels:
                    await update.message.reply_text(
                        "🤔 Я не понял, что ты хочешь сделать.\n\n"
                        "🎯 Добавь каналы:\n"
                        "• @meduzaproject\n"
                        "• @rbc_news\n\n"
                        "💡 Или используй /channels"
                    )
                else:
                    channels_list = "\n".join([f"• {ch}" for ch in user_channels])
                    await update.message.reply_text(
                        f"🤔 Я не понял, что ты хочешь сделать.\n\n"
                        f"📺 Твои каналы:\n{channels_list}\n\n"
                        f"💡 Попробуй:\n"
                        f"• Отправить дату: 15.12.2024\n"
                        f"• Добавить канал: @новый_канал\n"
                        f"• /digest - создать дайджест"
                    )
            
        except Exception as e:
            logger.error(f"Error processing message: {e}")
            await update.message.reply_text(f"❌ Произошла ошибка: {str(e)}")
    
    async def _create_digest_by_date(self, update: Update, date_str: str):
        """Создает дайджест по дате для сохраненных каналов пользователя"""
        user_id = update.effective_user.id
        
        try:
            # Парсим дату
            date = datetime.strptime(date_str, '%d.%m.%Y').date()
            
            # Получаем каналы пользователя
            channels = self.database.get_user_channels(user_id)
            
            if not channels:
                await update.message.reply_text(
                    "❌ У тебя нет каналов.\n\n"
                    "🎯 Сначала добавь каналы, просто отправь:\n"
                    "@название_канала"
                )
                return
            
            await update.message.reply_text(
                f"🚀 Начинаю создание дайджеста...\n\n"
                f"📺 Каналов: {len(channels)}\n"
                f"📅 Дата: {date.strftime('%d.%m.%Y')}\n"
                f"⏱️ Это займет 2-5 минут..."
            )
            
            # Собираем сообщения
            await update.message.reply_text("📥 Собираю новости из каналов...")
            messages = await self.message_collector.collect_messages(channels, date)
            
            if not messages:
                await update.message.reply_text(
                    "😔 Не удалось собрать новости за эту дату.\n\n"
                    "💡 Возможные причины:\n"
                    "• В каналах не было новостей в этот день\n"
                    "• Каналы недоступны или приватные\n"
                    "• Проблемы с подключением\n\n"
                    "🔄 Попробуй другую дату или проверь каналы командой /channels"
                )
                return
            
            await update.message.reply_text(f"✅ Собрал {len(messages)} новостей")
            
            # Кластеризуем новости
            await update.message.reply_text("🧠 Анализирую новости и группирую по темам...")
            clusters = await self.clusterer.cluster_messages(messages)
            
            await update.message.reply_text(f"✅ Создал {len(clusters)} тематических групп")
            
            # Генерируем дайджест
            await update.message.reply_text("✍️ Пишу краткий дайджест с помощью ИИ...")
            digest_text = await self.digest_generator.generate_digest(clusters)
            
            # Генерируем аудио
            await update.message.reply_text("🎵 Создаю аудио-файл...")
            audio_path = await self.tts_generator.generate_audio(digest_text)
            
            # Отправляем результат
            await update.message.reply_text("🎉 Готово! Твой дайджест готов!")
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
            
        except ValueError:
            await update.message.reply_text("❌ Неверный формат даты. Используй ДД.ММ.ГГГГ (например: 15.12.2024)")
        except Exception as e:
            import traceback
            logger.error(f"Error creating digest by date: {e}")
            logger.error(f"Traceback: {traceback.format_exc()}")
            # Показываем пользователю понятное сообщение
            error_message = str(e)
            if len(error_message) > 1000:
                error_message = error_message[:1000] + "..."
            await update.message.reply_text(f"❌ Ошибка при создании дайджеста:\n\n{error_message}")
    
    def _is_date_format(self, text: str) -> bool:
        """Проверяет, является ли текст датой в формате ДД.ММ.ГГГГ"""
        try:
            if '.' in text and len(text.split('.')) == 3:
                datetime.strptime(text, '%d.%m.%Y')
                return True
        except ValueError:
            pass
        return False

def main():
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
    application.add_handler(CommandHandler("channels", bot.channels_command))
    application.add_handler(CommandHandler("digest", bot.digest_command))
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, bot.handle_message))
    
    # Запускаем бота
    logger.info("Starting News Digest Bot...")
    application.run_polling()

if __name__ == '__main__':
    main()
