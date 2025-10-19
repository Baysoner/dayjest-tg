import asyncio
import logging
import os
import sys
import signal

# Настройка логирования
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)

logger = logging.getLogger(__name__)

class BotLauncher:
    def __init__(self):
        self.application = None
        self.shutdown_event = asyncio.Event()
    
    async def main(self):
        """Основная функция запуска бота"""
        try:
            # Проверяем конфигурацию
            from config import Config
            Config.validate()
            
            print("🤖 Запуск News Digest Bot...")
            print("Для остановки нажмите Ctrl+C")
            
            # Импортируем компоненты
            from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes
            from telegram import Update
            from main import NewsDigestBot
            
            # Создаем экземпляр бота
            bot = NewsDigestBot()
            
            # Создаем приложение
            self.application = Application.builder().token(Config.TELEGRAM_BOT_TOKEN).build()
            
            # Добавляем обработчики
            self.application.add_handler(CommandHandler("start", bot.start_command))
            self.application.add_handler(CommandHandler("help", bot.help_command))
            self.application.add_handler(CommandHandler("status", bot.status_command))
            self.application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, bot.handle_message))
            
            # Настраиваем обработчик сигналов
            self._setup_signal_handlers()
            
            # Запускаем бота
            logger.info("Starting News Digest Bot...")
            
            # Инициализируем приложение
            await self.application.initialize()
            await self.application.start()
            await self.application.updater.start_polling()
            
            # Ждем сигнал остановки
            await self.shutdown_event.wait()
            
        except KeyboardInterrupt:
            logger.info("Bot stopped by user")
        except Exception as e:
            logger.error(f"Error running bot: {e}")
            raise
        finally:
            await self.shutdown()
    
    def _setup_signal_handlers(self):
        """Настраивает обработчики сигналов для корректного завершения"""
        def signal_handler(signum, frame):
            logger.info(f"Received signal {signum}, shutting down...")
            self.shutdown_event.set()
        
        signal.signal(signal.SIGINT, signal_handler)
        signal.signal(signal.SIGTERM, signal_handler)
    
    async def shutdown(self):
        """Корректное завершение работы бота"""
        if self.application:
            logger.info("Shutting down bot...")
            try:
                # Завершаем работу бота
                await self.application.updater.stop()
                await self.application.stop()
                await self.application.shutdown()
                
                # Завершаем работу Telegram клиента
                from main import NewsDigestBot
                bot = NewsDigestBot()
                await bot.cleanup()
                
            except Exception as e:
                logger.error(f"Error during shutdown: {e}")

async def main():
    """Точка входа"""
    launcher = BotLauncher()
    await launcher.main()

if __name__ == '__main__':
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n👋 Бот остановлен пользователем")
    except Exception as e:
        print(f"❌ Ошибка при запуске бота: {e}")
        sys.exit(1)
