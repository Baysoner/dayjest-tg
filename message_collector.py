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
        self.client = TelegramClient('news_collector', Config.TELEGRAM_API_ID, Config.TELEGRAM_API_HASH)
        self._client_started = False
    
    async def disconnect(self):
        """Корректно отключает клиент"""
        if self._client_started and self.client.is_connected():
            await self.client.disconnect()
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
        # Проверяем и переподключаем клиент при необходимости
        if not self._client_started or not self.client.is_connected():
            try:
                await self.client.start()
                self._client_started = True
                logger.info("✅ Telegram client connected")
            except Exception as e:
                logger.error(f"❌ Failed to connect Telegram client: {e}")
                raise Exception(f"Не удалось подключиться к Telegram: {e}")
        
        messages = []
        # Создаем timezone-aware даты для корректного сравнения
        import pytz
        tz = pytz.UTC
        start_datetime = tz.localize(datetime.combine(target_date, datetime.min.time()))
        end_datetime = start_datetime + timedelta(days=1)
        
        successful_channels = 0
        failed_channels = []
        
        for channel in channels:
            try:
                logger.info(f"Trying to collect messages from {channel}")
                channel_messages = await self._collect_channel_messages(
                    channel, start_datetime, end_datetime
                )
                messages.extend(channel_messages)
                successful_channels += 1
                logger.info(f"✅ Collected {len(channel_messages)} messages from {channel}")
                
            except ChannelPrivateError:
                error_msg = f"❌ {channel} - приватный канал или нет доступа"
                logger.error(error_msg)
                failed_channels.append(f"{channel} (приватный)")
            except UsernameNotOccupiedError:
                error_msg = f"❌ {channel} - канал не существует"
                logger.error(error_msg)
                failed_channels.append(f"{channel} (не существует)")
            except Exception as e:
                error_msg = f"❌ {channel} - ошибка: {e}"
                logger.error(error_msg)
                failed_channels.append(f"{channel} (ошибка: {str(e)[:50]})")
        
        # Не отключаем клиент, чтобы можно было использовать повторно
        # await self.client.disconnect()
        
        # Проверяем результаты
        if not messages:
            error_details = "\n".join(failed_channels) if failed_channels else "Неизвестная ошибка"
            raise Exception(f"Не удалось собрать сообщения из каналов:\n{error_details}\n\nПроверьте:\n1. Правильность названий каналов\n2. Доступность каналов\n3. Подписку на каналы")
        
        # Фильтруем и очищаем сообщения
        filtered_messages = self._filter_and_clean_messages(messages)
        
        logger.info(f"✅ Successfully collected {len(filtered_messages)} messages from {successful_channels} channels")
        if failed_channels:
            logger.warning(f"⚠️ Failed channels: {', '.join(failed_channels)}")
        
        return filtered_messages
    
    async def _collect_channel_messages(self, channel: str, start_date: datetime, end_date: datetime) -> List[Dict[str, Any]]:
        """Собирает сообщения из одного канала за указанный период"""
        try:
            # Получаем канал
            entity = await self.client.get_entity(channel)
            
            messages = []
            async for message in self.client.iter_messages(
                entity, 
                limit=100  # Ограничиваем количество для производительности
            ):
                # Проверяем, что сообщение в нужном временном диапазоне
                if message.date < start_date:
                    break
                if message.date >= end_date:
                    continue
                
                # Пропускаем сообщения без текста
                if not message.text:
                    continue
                
                # Пропускаем слишком короткие сообщения
                if len(message.text.strip()) < 50:
                    continue
                
                message_data = {
                    'id': message.id,
                    'text': message.text,
                    'date': message.date,
                    'channel': channel,
                    'views': getattr(message, 'views', 0),
                    'forwards': getattr(message, 'forwards', 0),
                    'replies': getattr(message.replies, 'replies', 0) if message.replies else 0
                }
                
                messages.append(message_data)
            
            return messages
            
        except ChannelPrivateError:
            logger.error(f"Channel {channel} is private or access denied")
            return []
        except UsernameNotOccupiedError:
            logger.error(f"Channel {channel} does not exist")
            return []
        except Exception as e:
            logger.error(f"Error accessing channel {channel}: {e}")
            return []
    
    def _filter_and_clean_messages(self, messages: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Фильтрует и очищает собранные сообщения"""
        filtered_messages = []
        
        for message in messages:
            text = message['text'].strip()
            
            # Убираем рекламу и служебные сообщения
            if self._is_advertisement(text):
                continue
            
            # Убираем дубликаты (по первым 100 символам)
            if self._is_duplicate(text, filtered_messages):
                continue
            
            # Очищаем текст от лишних символов
            cleaned_text = self._clean_text(text)
            
            if len(cleaned_text) < 30:  # Минимальная длина после очистки
                continue
            
            message['text'] = cleaned_text
            filtered_messages.append(message)
        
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
        
        # Убираем Telegram-специфичные символы
        text = re.sub(r'@\w+', '', text)  # Убираем упоминания
        text = re.sub(r'#\w+', '', text)  # Убираем хештеги
        
        # Убираем множественные знаки препинания
        text = re.sub(r'[.]{2,}', '.', text)
        text = re.sub(r'[!]{2,}', '!', text)
        text = re.sub(r'[?]{2,}', '?', text)
        
        # Убираем лишние пробелы в начале и конце
        text = text.strip()
        
        return text
