"""
Модуль для генерации дайджеста новостей с помощью LLM (Qwen)
"""

import logging
import json
from typing import List, Dict, Any
import requests
from datetime import datetime

from config import Config

logger = logging.getLogger(__name__)

class DigestGenerator:
    def __init__(self):
        self.api_key = Config.OPENROUTER_API_KEY
        self.model = Config.OPENROUTER_MODEL
        self.base_url = Config.OPENROUTER_BASE_URL
    
    async def generate_digest(self, clusters: List[Dict[str, Any]]) -> str:
        """
        Генерирует дайджест новостей на основе кластеров
        
        Args:
            clusters: Список кластеров с новостями
            
        Returns:
            Сформированный дайджест
        """
        if not clusters:
            return "Новостей для дайджеста не найдено."
        
        logger.info(f"Generating digest for {len(clusters)} clusters")
        
        # Подготавливаем данные для LLM
        cluster_data = self._prepare_cluster_data(clusters)
        
        # Формируем промпт
        prompt = self._create_prompt(cluster_data)
        
        try:
            # Отправляем запрос к OpenRouter API
            digest_text = await self._call_openrouter_api(prompt)
            
            # Постобработка результата
            processed_digest = self._postprocess_digest(digest_text)
            
            logger.info("Digest generated successfully")
            return processed_digest
            
        except Exception as e:
            logger.error(f"Error generating digest: {e}")
            # Возвращаем простой дайджест в случае ошибки
            return self._create_fallback_digest(clusters)
    
    def _prepare_cluster_data(self, clusters: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Подготавливает данные кластеров для LLM"""
        prepared_clusters = []
        
        # Берем больше кластеров (до 10) и больше сообщений из каждого (до 5)
        max_clusters = min(10, len(clusters))
        for i, cluster in enumerate(clusters[:max_clusters]):
            theme = cluster['theme']
            # Берем до 5 сообщений из каждого кластера для более подробного дайджеста
            max_messages = min(5, len(cluster['messages']))
            messages = cluster['messages'][:max_messages]
            
            # Создаем краткое описание каждого сообщения
            message_summaries = []
            for msg in messages:
                summary = self._create_message_summary(msg)
                message_summaries.append(summary)
            
            prepared_clusters.append({
                'theme': theme,
                'message_count': len(cluster['messages']),
                'summaries': message_summaries
            })
        
        return prepared_clusters
    
    def _create_message_summary(self, message: Dict[str, Any]) -> str:
        """Создает краткое описание сообщения"""
        text = message['text']
        
        # Увеличиваем лимит для более подробного дайджеста
        if len(text) > 500:
            text = text[:500] + "..."
        
        # Добавляем информацию о популярности только если она значимая
        popularity_info = []
        if message.get('views', 0) > 1000:
            views = message['views']
            if views >= 1000000:
                popularity_info.append(f"просмотров: {views/1000000:.1f}М")
            elif views >= 1000:
                popularity_info.append(f"просмотров: {views/1000:.1f}К")
            else:
                popularity_info.append(f"просмотров: {views}")
        if message.get('forwards', 0) > 100:
            popularity_info.append(f"пересылок: {message['forwards']}")
        if message.get('replies', 0) > 50:
            popularity_info.append(f"ответов: {message['replies']}")
        
        popularity_str = f" ({', '.join(popularity_info)})" if popularity_info else ""
        
        return f"{text}{popularity_str}"
    
    def _create_prompt(self, cluster_data: List[Dict[str, Any]]) -> str:
        """Создает промпт для LLM"""
        current_date = datetime.now().strftime("%d.%m.%Y")
        
        prompt = f"""Ты - опытный журналист, который создает краткие дайджесты новостей. 

Создай информативный и интересный дайджест новостей на {current_date} на основе следующих тематических групп:

"""
        
        for i, cluster in enumerate(cluster_data, 1):
            prompt += f"\n{i}. ТЕМА: {cluster['theme']} ({cluster['message_count']} новостей)\n"
            prompt += "Новости:\n"
            
            for j, summary in enumerate(cluster['summaries'], 1):
                prompt += f"  - {summary}\n"
        
        prompt += """

ТРЕБОВАНИЯ К ДАЙДЖЕСТУ:
1. Начни с краткого введения (2-3 предложения) о том, что произошло за день
2. Для каждой темы создай подробный раздел (4-6 предложений), описывающий основные события
3. Выдели самые важные и интересные события, упомяни конкретные детали
4. Используй живой, понятный язык, избегай сухих формулировок
5. Избегай повторений, но не бойся упомянуть важные детали из разных источников
6. Заверши кратким резюме (2-3 предложения) с общими выводами
7. Общий объем: 800-1200 слов (дайджест должен быть подробным и информативным)
8. Пиши на русском языке
9. НЕ используй форматирование типа **Тема 23** или **Тема 5** - просто пиши названия тем как обычный текст
10. Структурируй дайджест по темам, но без явных заголовков - просто начинай новый абзац для новой темы

ФОРМАТ ОТВЕТА:
Введи только текст дайджеста без дополнительных комментариев, без markdown форматирования, без заголовков с **. Просто связный текст с абзацами."""

        return prompt
    
    async def _call_openrouter_api(self, prompt: str) -> str:
        """Вызывает OpenRouter API для генерации дайджеста"""
        headers = {
            'Authorization': f'Bearer {self.api_key}',
            'Content-Type': 'application/json',
            'HTTP-Referer': 'https://github.com/your-repo',  # Опционально
            'X-Title': 'News Digest Bot'  # Опционально
        }
        
        data = {
            "model": self.model,
            "messages": [
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            "max_tokens": 2500,  # Увеличиваем для более подробного дайджеста
            "temperature": 0.7,
            "top_p": 0.9
        }
        
        try:
            response = requests.post(
                f"{self.base_url}/chat/completions",
                headers=headers,
                json=data,
                timeout=60
            )
            
            if response.status_code == 200:
                result = response.json()
                
                if 'choices' in result and len(result['choices']) > 0:
                    return result['choices'][0]['message']['content']
                else:
                    raise Exception(f"Unexpected API response: {result}")
            else:
                raise Exception(f"API request failed with status {response.status_code}: {response.text}")
                
        except requests.exceptions.Timeout:
            raise Exception("API request timed out")
        except requests.exceptions.RequestException as e:
            raise Exception(f"API request failed: {e}")
        except json.JSONDecodeError as e:
            raise Exception(f"Failed to parse API response: {e}")
    
    def _postprocess_digest(self, digest_text: str) -> str:
        """Постобработка сгенерированного дайджеста"""
        # Очищаем от лишних символов
        digest_text = digest_text.strip()
        
        # Убираем возможные артефакты API
        if digest_text.startswith('"') and digest_text.endswith('"'):
            digest_text = digest_text[1:-1]
        
        # Исправляем возможные проблемы с кодировкой
        digest_text = digest_text.replace('\\n', '\n')
        digest_text = digest_text.replace('\\"', '"')
        
        # Добавляем заголовок если его нет
        if not digest_text.startswith(('Новостной дайджест', 'Дайджест новостей', 'Сводка новостей')):
            current_date = datetime.now().strftime("%d.%m.%Y")
            digest_text = f"📰 Новостной дайджест за {current_date}\n\n{digest_text}"
        
        return digest_text
    
    def _create_fallback_digest(self, clusters: List[Dict[str, Any]]) -> str:
        """Создает простой дайджест в случае ошибки с LLM"""
        current_date = datetime.now().strftime("%d.%m.%Y")
        
        digest = f"📰 Новостной дайджест за {current_date}\n\n"
        digest += "Краткая сводка основных новостей по темам:\n\n"
        
        for i, cluster in enumerate(clusters[:5], 1):
            theme = cluster['theme']
            message_count = len(cluster['messages'])
            representative = cluster.get('representative')
            
            digest += f"{i}. {theme}\n"
            digest += f"   Количество новостей: {message_count}\n"
            
            if representative:
                text = representative['text']
                if len(text) > 200:
                    text = text[:200] + "..."
                digest += f"   Основная новость: {text}\n"
            
            digest += "\n"
        
        digest += "Это автоматически сгенерированная сводка новостей."
        
        return digest
