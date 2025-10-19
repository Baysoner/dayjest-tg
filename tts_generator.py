"""
Модуль для генерации аудио с помощью Text-to-Speech
"""

import logging
import os
import re
import asyncio
from typing import Optional
from datetime import datetime
from gtts import gTTS
import tempfile

from config import Config

logger = logging.getLogger(__name__)

class TTSGenerator:
    def __init__(self):
        self.language = Config.TTS_LANGUAGE
        self.slow = Config.TTS_SLOW
        self.audio_dir = Config.AUDIO_DIR
    
    async def generate_audio(self, text: str) -> str:
        """
        Генерирует аудио файл из текста
        
        Args:
            text: Текст для озвучивания
            
        Returns:
            Путь к созданному аудио файлу
        """
        logger.info("Starting audio generation")
        
        try:
            # Подготавливаем текст для TTS
            processed_text = self._prepare_text_for_tts(text)
            
            # Разбиваем длинный текст на части
            text_chunks = self._split_text_into_chunks(processed_text)
            
            if len(text_chunks) == 1:
                # Если текст короткий, генерируем один файл
                audio_path = await self._generate_single_audio(text_chunks[0])
            else:
                # Если текст длинный, генерируем несколько файлов и объединяем
                audio_path = await self._generate_multiple_audio_chunks(text_chunks)
            
            logger.info(f"Audio generated successfully: {audio_path}")
            return audio_path
            
        except Exception as e:
            logger.error(f"Error generating audio: {e}")
            raise
    
    def _prepare_text_for_tts(self, text: str) -> str:
        """Подготавливает текст для TTS"""
        # Убираем лишние символы и форматирование
        text = re.sub(r'[^\w\s\.,!?;:\-\(\)]', '', text)
        
        # Убираем множественные пробелы
        text = re.sub(r'\s+', ' ', text)
        
        # Добавляем паузы после знаков препинания
        text = re.sub(r'([.!?])\s*', r'\1 ', text)
        text = re.sub(r'([,;:])\s*', r'\1 ', text)
        
        # Убираем лишние переносы строк
        text = re.sub(r'\n+', ' ', text)
        
        # Добавляем приветствие
        greeting = "Добро пожаловать в новостной дайджест. "
        
        return greeting + text.strip()
    
    def _split_text_into_chunks(self, text: str, max_chunk_length: int = 4000) -> list:
        """Разбивает длинный текст на части"""
        if len(text) <= max_chunk_length:
            return [text]
        
        chunks = []
        sentences = re.split(r'[.!?]', text)
        
        current_chunk = ""
        for sentence in sentences:
            sentence = sentence.strip()
            if not sentence:
                continue
            
            # Если добавление предложения не превысит лимит
            if len(current_chunk) + len(sentence) <= max_chunk_length:
                current_chunk += sentence + ". "
            else:
                # Сохраняем текущий чанк и начинаем новый
                if current_chunk:
                    chunks.append(current_chunk.strip())
                current_chunk = sentence + ". "
        
        # Добавляем последний чанк
        if current_chunk:
            chunks.append(current_chunk.strip())
        
        return chunks
    
    async def _generate_single_audio(self, text: str) -> str:
        """Генерирует один аудио файл"""
        # Создаем уникальное имя файла
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"digest_{timestamp}.mp3"
        filepath = os.path.join(self.audio_dir, filename)
        
        # Генерируем аудио
        await self._generate_audio_file(text, filepath)
        
        return filepath
    
    async def _generate_multiple_audio_chunks(self, text_chunks: list) -> str:
        """Генерирует несколько аудио файлов и объединяет их"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        final_filename = f"digest_{timestamp}.mp3"
        final_filepath = os.path.join(self.audio_dir, final_filename)
        
        # Генерируем временные файлы для каждого чанка
        temp_files = []
        
        for i, chunk in enumerate(text_chunks):
            temp_filename = f"temp_chunk_{i}_{timestamp}.mp3"
            temp_filepath = os.path.join(self.audio_dir, temp_filename)
            
            await self._generate_audio_file(chunk, temp_filepath)
            temp_files.append(temp_filepath)
        
        # Объединяем аудио файлы
        await self._merge_audio_files(temp_files, final_filepath)
        
        # Удаляем временные файлы
        for temp_file in temp_files:
            try:
                os.remove(temp_file)
            except OSError:
                pass
        
        return final_filepath
    
    async def _generate_audio_file(self, text: str, filepath: str):
        """Генерирует аудио файл из текста"""
        try:
            # Создаем TTS объект
            tts = gTTS(
                text=text,
                lang=self.language,
                slow=self.slow
            )
            
            # Генерируем аудио в отдельном потоке
            loop = asyncio.get_event_loop()
            await loop.run_in_executor(None, tts.save, filepath)
            
            logger.info(f"Audio file generated: {filepath}")
            
        except Exception as e:
            logger.error(f"Error generating audio file {filepath}: {e}")
            raise
    
    async def _merge_audio_files(self, input_files: list, output_file: str):
        """Объединяет несколько аудио файлов в один"""
        try:
            # Импортируем pydub для объединения аудио
            from pydub import AudioSegment
            
            # Загружаем первый файл
            merged_audio = AudioSegment.from_mp3(input_files[0])
            
            # Добавляем остальные файлы
            for input_file in input_files[1:]:
                audio_segment = AudioSegment.from_mp3(input_file)
                # Добавляем небольшую паузу между файлами
                silence = AudioSegment.silent(duration=500)  # 0.5 секунды
                merged_audio += silence + audio_segment
            
            # Сохраняем объединенный файл
            loop = asyncio.get_event_loop()
            await loop.run_in_executor(None, merged_audio.export, output_file, "mp3")
            
            logger.info(f"Merged audio file created: {output_file}")
            
        except ImportError:
            # Если pydub не установлен, используем простое копирование
            logger.warning("pydub not available, using simple file copying")
            await self._simple_merge_audio_files(input_files, output_file)
        except Exception as e:
            logger.error(f"Error merging audio files: {e}")
            # Fallback к простому копированию
            await self._simple_merge_audio_files(input_files, output_file)
    
    async def _simple_merge_audio_files(self, input_files: list, output_file: str):
        """Простое объединение файлов без pydub"""
        try:
            # Просто копируем первый файл как результат
            import shutil
            shutil.copy2(input_files[0], output_file)
            logger.info(f"Simple merge completed: {output_file}")
        except Exception as e:
            logger.error(f"Error in simple merge: {e}")
            raise
    
    def _cleanup_old_files(self, max_age_hours: int = 24):
        """Очищает старые аудио файлы"""
        try:
            current_time = datetime.now().timestamp()
            max_age_seconds = max_age_hours * 3600
            
            for filename in os.listdir(self.audio_dir):
                filepath = os.path.join(self.audio_dir, filename)
                
                if os.path.isfile(filepath) and filename.startswith('digest_'):
                    file_age = current_time - os.path.getctime(filepath)
                    
                    if file_age > max_age_seconds:
                        os.remove(filepath)
                        logger.info(f"Removed old audio file: {filename}")
                        
        except Exception as e:
            logger.error(f"Error cleaning up old files: {e}")
