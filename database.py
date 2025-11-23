#!/usr/bin/env python3
"""
Модуль для работы с базой данных пользователей и их каналов
"""

import sqlite3
import logging
from typing import List, Optional
from datetime import datetime

logger = logging.getLogger(__name__)

class Database:
    def __init__(self, db_path: str = "users.db"):
        self.db_path = db_path
        self.init_database()
    
    def init_database(self):
        """Инициализирует базу данных и создает необходимые таблицы"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                # Создаем таблицу пользователей
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS users (
                        user_id INTEGER PRIMARY KEY,
                        username TEXT,
                        first_name TEXT,
                        last_name TEXT,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    )
                """)
                
                # Создаем таблицу каналов пользователей
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS user_channels (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        user_id INTEGER,
                        channel_name TEXT NOT NULL,
                        added_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        FOREIGN KEY (user_id) REFERENCES users (user_id)
                    )
                """)
                
                # Создаем индекс для быстрого поиска каналов пользователя
                cursor.execute("""
                    CREATE INDEX IF NOT EXISTS idx_user_channels_user_id 
                    ON user_channels (user_id)
                """)
                
                conn.commit()
                logger.info("✅ Database initialized successfully")
                
        except Exception as e:
            logger.error(f"❌ Error initializing database: {e}")
            raise
    
    def add_user(self, user_id: int, username: str = None, first_name: str = None, last_name: str = None):
        """Добавляет или обновляет информацию о пользователе"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                # Проверяем, существует ли пользователь
                cursor.execute("SELECT user_id FROM users WHERE user_id = ?", (user_id,))
                existing_user = cursor.fetchone()
                
                if existing_user:
                    # Обновляем информацию о пользователе
                    cursor.execute("""
                        UPDATE users 
                        SET username = ?, first_name = ?, last_name = ?
                        WHERE user_id = ?
                    """, (username, first_name, last_name, user_id))
                else:
                    # Добавляем нового пользователя
                    cursor.execute("""
                        INSERT INTO users (user_id, username, first_name, last_name)
                        VALUES (?, ?, ?, ?)
                    """, (user_id, username, first_name, last_name))
                
                conn.commit()
                logger.info(f"✅ User {user_id} added/updated successfully")
                
        except Exception as e:
            logger.error(f"❌ Error adding user {user_id}: {e}")
            raise
    
    def add_channel(self, user_id: int, channel_name: str) -> bool:
        """Добавляет канал в список пользователя"""
        try:
            # Нормализуем название канала
            if not channel_name.startswith('@'):
                channel_name = '@' + channel_name
            
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                # Проверяем, не добавлен ли уже этот канал
                cursor.execute("""
                    SELECT id FROM user_channels 
                    WHERE user_id = ? AND channel_name = ?
                """, (user_id, channel_name))
                
                if cursor.fetchone():
                    return False  # Канал уже добавлен
                
                # Добавляем канал
                cursor.execute("""
                    INSERT INTO user_channels (user_id, channel_name)
                    VALUES (?, ?)
                """, (user_id, channel_name))
                
                conn.commit()
                logger.info(f"✅ Channel {channel_name} added for user {user_id}")
                return True
                
        except Exception as e:
            logger.error(f"❌ Error adding channel {channel_name} for user {user_id}: {e}")
            raise
    
    def remove_channel(self, user_id: int, channel_name: str) -> bool:
        """Удаляет канал из списка пользователя"""
        try:
            # Нормализуем название канала
            if not channel_name.startswith('@'):
                channel_name = '@' + channel_name
            
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                cursor.execute("""
                    DELETE FROM user_channels 
                    WHERE user_id = ? AND channel_name = ?
                """, (user_id, channel_name))
                
                deleted_count = cursor.rowcount
                conn.commit()
                
                if deleted_count > 0:
                    logger.info(f"✅ Channel {channel_name} removed for user {user_id}")
                    return True
                else:
                    logger.info(f"⚠️ Channel {channel_name} not found for user {user_id}")
                    return False
                
        except Exception as e:
            logger.error(f"❌ Error removing channel {channel_name} for user {user_id}: {e}")
            raise
    
    def get_user_channels(self, user_id: int) -> List[str]:
        """Получает список каналов пользователя"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                cursor.execute("""
                    SELECT channel_name FROM user_channels 
                    WHERE user_id = ? 
                    ORDER BY added_at ASC
                """, (user_id,))
                
                channels = [row[0] for row in cursor.fetchall()]
                logger.info(f"✅ Retrieved {len(channels)} channels for user {user_id}")
                return channels
                
        except Exception as e:
            logger.error(f"❌ Error getting channels for user {user_id}: {e}")
            return []
    
    def clear_user_channels(self, user_id: int) -> bool:
        """Очищает все каналы пользователя"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                cursor.execute("DELETE FROM user_channels WHERE user_id = ?", (user_id,))
                deleted_count = cursor.rowcount
                conn.commit()
                
                logger.info(f"✅ Cleared {deleted_count} channels for user {user_id}")
                return deleted_count > 0
                
        except Exception as e:
            logger.error(f"❌ Error clearing channels for user {user_id}: {e}")
            return False
    
    def get_user_info(self, user_id: int) -> Optional[dict]:
        """Получает информацию о пользователе"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                cursor.execute("""
                    SELECT user_id, username, first_name, last_name, created_at
                    FROM users WHERE user_id = ?
                """, (user_id,))
                
                row = cursor.fetchone()
                if row:
                    return {
                        'user_id': row[0],
                        'username': row[1],
                        'first_name': row[2],
                        'last_name': row[3],
                        'created_at': row[4]
                    }
                return None
                
        except Exception as e:
            logger.error(f"❌ Error getting user info for {user_id}: {e}")
            return None


