"""
Модуль для сбора сообщений из Telegram каналов
"""

import asyncio
import logging
from datetime import datetime, timedelta
from typing import List, Dict, Any
import re

from telethon import TelegramClient
from telethon.tl.types import Message as TelegramMessage
from telethon.errors import ChannelPrivateError, UsernameNotOccupiedError

from config import Config

logger = logging.getLogger(__name__)

class MessageCollector:
    def __init__(self):
        self._client = None
        self._client_started = False
    
    def _get_client(self):
        """Получает или создает клиент (только когда event loop запущен)"""
        if self._client is None:
            import asyncio
            try:
                loop = asyncio.get_running_loop()
            except RuntimeError:
                loop = None
            self._client = TelegramClient('news_collector', Config.TELEGRAM_API_ID, Config.TELEGRAM_API_HASH, loop=loop)
        return self._client
    
    async def disconnect(self):
        """Корректно отключает клиент"""
        if self._client and self._client_started and self._client.is_connected():
            await self._client.disconnect()
            self._client_started = False
            logger.info("✅ Telegram client disconnected")
    
    async def collect_messages(self, channels: List[str], target_date: datetime.date) -> List[Dict[str, Any]]:
        """
        Собирает сообщения из указанных каналов за указанную дату
        
        Args:
            channels: Список каналов (например, ['@channel1', '@channel2'])
            target_date: Дата для сбора сообщений
            
        Returns:
            Список словарей с информацией о сообщениях
        """
        # Создаем клиент только когда event loop уже запущен
        client = self._get_client()
        
        # Проверяем и переподключаем клиент при необходимости
        if not self._client_started or not client.is_connected():
            try:
                import os
                session_file = 'news_collector.session'
                if not os.path.exists(session_file):
                    logger.warning(f"Файл сессии {session_file} не найден. Потребуется авторизация.")
                
                logger.info("Подключаюсь к Telegram...")
                await client.start()
                self._client_started = True
                logger.info("✅ Telegram client connected")
            except Exception as e:
                import traceback
                logger.error(f"❌ Failed to connect Telegram client: {e}")
                logger.error(f"Traceback: {traceback.format_exc()}")
                
                error_msg = str(e)
                if "phone" in error_msg.lower() or "auth" in error_msg.lower():
                    raise Exception(
                        f"Требуется авторизация в Telegram.\n\n"
                        f"💡 Выполните авторизацию:\n"
                        f"python3 -c \"\n"
                        f"import asyncio\n"
                        f"from telethon import TelegramClient\n"
                        f"from config import Config\n"
                        f"async def auth():\n"
                        f"    client = TelegramClient('news_collector', Config.TELEGRAM_API_ID, Config.TELEGRAM_API_HASH)\n"
                        f"    await client.start()\n"
                        f"    print('✅ Авторизация завершена!')\n"
                        f"    await client.disconnect()\n"
                        f"asyncio.run(auth())\n"
                        f"\""
                    )
                else:
                    raise Exception(
                        f"Не удалось подключиться к Telegram: {error_msg}\n\n"
                        f"💡 Проверьте:\n"
                        f"1. Правильность TELEGRAM_API_ID и TELEGRAM_API_HASH в .env\n"
                        f"2. Наличие файла news_collector.session (если нет - выполните авторизацию)\n"
                        f"3. Интернет-соединение"
                    )
        
        if not channels:
            raise Exception("Список каналов пуст")
        
        # Проверяем формат каналов
        invalid_channels = [ch for ch in channels if not ch.startswith('@')]
        if invalid_channels:
            raise Exception(
                f"Некорректный формат каналов: {', '.join(invalid_channels)}\n\n"
                f"💡 Каналы должны начинаться с символа @\n"
                f"Пример: @meduzaproject, @rbc_news"
            )
        
        messages = []
        # Создаем timezone-aware даты для корректного сравнения
        import pytz
        tz = pytz.UTC
        start_datetime = tz.localize(datetime.combine(target_date, datetime.min.time()))
        end_datetime = start_datetime + timedelta(days=1)
        
        logger.info(f"Начинаю сбор сообщений из {len(channels)} каналов за {target_date}")
        
        successful_channels = 0
        failed_channels = []
        
        for channel in channels:
            try:
                logger.info(f"Попытка собрать сообщения из {channel}...")
                channel_messages = await self._collect_channel_messages(
                    client, channel, start_datetime, end_datetime
                )
                
                # Если не нашли сообщения за указанную дату, пробуем собрать за последние 3 дня
                if not channel_messages:
                    logger.info(f"Не найдено сообщений за {target_date}, пробую собрать за последние 3 дня...")
                    extended_start = start_datetime - timedelta(days=3)
                    channel_messages = await self._collect_channel_messages(
                        client, channel, extended_start, end_datetime
                    )
                    if channel_messages:
                        # Фильтруем только сообщения за нужную дату или близкие к ней
                        filtered = []
                        for msg in channel_messages:
                            msg_date = msg['date']
                            # Берем сообщения в пределах 2 дней от указанной даты
                            if start_datetime - timedelta(days=2) <= msg_date <= end_datetime:
                                filtered.append(msg)
                        channel_messages = filtered
                        logger.info(f"Найдено {len(channel_messages)} сообщений за расширенный период")
                
                if channel_messages:
                    messages.extend(channel_messages)
                    successful_channels += 1
                    logger.info(f"✅ Собрано {len(channel_messages)} сообщений из {channel}")
                else:
                    logger.warning(f"⚠️ Не найдено сообщений в {channel} за {target_date} и последние 3 дня")
                    failed_channels.append(f"{channel} (нет сообщений)")
                
            except ChannelPrivateError as e:
                error_msg = f"❌ {channel} - приватный канал или нет доступа"
                logger.error(error_msg)
                logger.error(f"Детали: {e}")
                failed_channels.append(f"{channel} (приватный канал)")
            except UsernameNotOccupiedError as e:
                error_msg = f"❌ {channel} - канал не существует"
                logger.error(error_msg)
                logger.error(f"Детали: {e}")
                failed_channels.append(f"{channel} (не существует)")
            except Exception as e:
                import traceback
                error_msg = f"❌ {channel} - ошибка: {e}"
                logger.error(error_msg)
                logger.error(f"Traceback: {traceback.format_exc()}")
                failed_channels.append(f"{channel} (ошибка: {str(e)[:100]})")
        
        # Не отключаем клиент, чтобы можно было использовать повторно
        
        # Проверяем результаты
        if not messages:
            if failed_channels:
                error_details = "\n".join([f"• {ch}" for ch in failed_channels])
                raise Exception(
                    f"Не удалось собрать сообщения из каналов:\n\n{error_details}\n\n"
                    f"💡 Возможные решения:\n"
                    f"1. Проверьте правильность названий каналов (должны начинаться с @)\n"
                    f"2. Убедитесь, что вы подписаны на каналы\n"
                    f"3. Попробуйте другую дату (возможно, в этот день не было новостей)\n"
                    f"4. Проверьте, что каналы публичные и доступны"
                )
            else:
                raise Exception(
                    f"Не удалось собрать сообщения из каналов.\n\n"
                    f"💡 Возможные причины:\n"
                    f"1. В каналах не было новостей за {target_date.strftime('%d.%m.%Y')}\n"
                    f"2. Каналы недоступны или приватные\n"
                    f"3. Проблемы с подключением к Telegram\n\n"
                    f"Попробуйте другую дату или проверьте каналы командой /channels"
                )
        
        # Фильтруем и очищаем сообщения
        filtered_messages = self._filter_and_clean_messages(messages)
        
        logger.info(f"✅ Successfully collected {len(filtered_messages)} messages from {successful_channels} channels")
        if failed_channels:
            logger.warning(f"⚠️ Failed channels: {', '.join(failed_channels)}")
        
        return filtered_messages
    
    async def _collect_channel_messages(self, client, channel: str, start_date: datetime, end_date: datetime) -> List[Dict[str, Any]]:
        """Собирает сообщения из одного канала за указанный период"""
        try:
            # Получаем канал
            logger.info(f"Получаю информацию о канале {channel}...")
            entity = await client.get_entity(channel)
            logger.info(f"Канал {channel} найден, начинаю сбор сообщений...")
            logger.info(f"Ищу сообщения с {start_date} по {end_date}")
            
            messages = []
            message_count = 0
            skipped_no_text = 0
            skipped_short = 0
            skipped_date = 0
            
            # Увеличиваем лимит и собираем больше сообщений
            # Собираем сообщения от новых к старым
            async for message in client.iter_messages(
                entity, 
                limit=500  # Увеличиваем лимит для лучшего покрытия
            ):
                message_count += 1
                
                # Проверяем, что сообщение в нужном временном диапазоне
                # Делаем более мягкую проверку - берем сообщения в пределах 24 часов от указанной даты
                if message.date < start_date - timedelta(hours=12):
                    # Если сообщение слишком старое, прекращаем поиск
                    logger.debug(f"Достигнута нижняя граница даты для {channel}, собрано {len(messages)} сообщений")
                    break
                if message.date >= end_date + timedelta(hours=12):
                    skipped_date += 1
                    continue
                
                # Пропускаем сообщения без текста
                if not message.text or not message.text.strip():
                    skipped_no_text += 1
                    continue
                
                # Уменьшаем минимальную длину - многие новости могут быть короче 50 символов
                text = message.text.strip()
                if len(text) < 30:
                    skipped_short += 1
                    continue
                
                message_data = {
                    'id': message.id,
                    'text': text,
                    'date': message.date,
                    'channel': channel,
                    'views': getattr(message, 'views', 0),
                    'forwards': getattr(message, 'forwards', 0),
                    'replies': getattr(message.replies, 'replies', 0) if message.replies else 0
                }
                
                messages.append(message_data)
            
            logger.info(
                f"Канал {channel}: проверено {message_count} сообщений, "
                f"найдено {len(messages)} подходящих "
                f"(пропущено: без текста={skipped_no_text}, короткие={skipped_short}, не по дате={skipped_date})"
            )
            return messages
            
        except ChannelPrivateError as e:
            logger.error(f"Channel {channel} is private or access denied: {e}")
            raise  # Пробрасываем дальше для правильной обработки
        except UsernameNotOccupiedError as e:
            logger.error(f"Channel {channel} does not exist: {e}")
            raise  # Пробрасываем дальше для правильной обработки
        except Exception as e:
            import traceback
            logger.error(f"Error accessing channel {channel}: {e}")
            logger.error(f"Traceback: {traceback.format_exc()}")
            raise  # Пробрасываем дальше для правильной обработки
    
    def _filter_and_clean_messages(self, messages: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Фильтрует и очищает собранные сообщения"""
        filtered_messages = []
        
        for message in messages:
            text = message['text'].strip()
            
            # Убираем рекламу и служебные сообщения (но делаем проверку более мягкой)
            if self._is_advertisement(text):
                continue
            
            # Убираем дубликаты (по первым 100 символам)
            if self._is_duplicate(text, filtered_messages):
                continue
            
            # Очищаем текст от лишних символов
            cleaned_text = self._clean_text(text)
            
            # Уменьшаем минимальную длину после очистки
            if len(cleaned_text) < 20:  # Минимальная длина после очистки
                continue
            
            message['text'] = cleaned_text
            filtered_messages.append(message)
        
        logger.info(f"После фильтрации осталось {len(filtered_messages)} из {len(messages)} сообщений")
        return filtered_messages
    
    def _is_advertisement(self, text: str) -> bool:
        """Проверяет, является ли сообщение рекламой"""
        ad_keywords = [
            'реклама', 'промо', 'акция', 'скидка', 'купон', 'заказать',
            'звоните', 'телефон', 'сайт', 'www.', 'http', 'telegram.me',
            'приглашаем', 'магазин', 'доставка', 'покупка', 'товар'
        ]
        
        text_lower = text.lower()
        
        # Если сообщение содержит много рекламных слов
        ad_count = sum(1 for keyword in ad_keywords if keyword in text_lower)
        
        # Если сообщение слишком короткое и содержит рекламные слова
        if len(text) < 200 and ad_count >= 2:
            return True
        
        # Если сообщение содержит ссылки и рекламные слова
        if ('http' in text_lower or 'www.' in text_lower) and ad_count >= 1:
            return True
        
        return False
    
    def _is_duplicate(self, text: str, existing_messages: List[Dict[str, Any]]) -> bool:
        """Проверяет, является ли сообщение дубликатом"""
        text_start = text[:100].lower()
        
        for existing in existing_messages:
            existing_start = existing['text'][:100].lower()
            
            # Если первые 100 символов совпадают на 80% и более
            similarity = self._calculate_similarity(text_start, existing_start)
            if similarity > 0.8:
                return True
        
        return False
    
    def _calculate_similarity(self, text1: str, text2: str) -> float:
        """Вычисляет схожесть двух текстов"""
        if not text1 or not text2:
            return 0.0
        
        # Простой алгоритм схожести на основе общих слов
        words1 = set(text1.split())
        words2 = set(text2.split())
        
        if not words1 or not words2:
            return 0.0
        
        intersection = len(words1.intersection(words2))
        union = len(words1.union(words2))
        
        return intersection / union if union > 0 else 0.0
    
    def _clean_text(self, text: str) -> str:
        """Очищает текст от лишних символов и форматирования"""
        # Убираем лишние пробелы и переносы строк
        text = re.sub(r'\s+', ' ', text)
        
        # НЕ убираем упоминания и хештеги - они могут быть важны для контекста
        # text = re.sub(r'@\w+', '', text)  # Убираем упоминания
        # text = re.sub(r'#\w+', '', text)  # Убираем хештеги
        
        # Убираем множественные знаки препинания
        text = re.sub(r'[.]{3,}', '...', text)  # Оставляем троеточие
        text = re.sub(r'[!]{2,}', '!', text)
        text = re.sub(r'[?]{2,}', '?', text)
        
        # Убираем лишние пробелы в начале и конце
        text = text.strip()
        
        return text
