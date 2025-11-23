"""
Модуль для кластеризации новостей по темам
"""

import logging
import re
from typing import List, Dict, Any, Tuple
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.cluster import KMeans, DBSCAN
from sklearn.metrics.pairwise import cosine_similarity
from sentence_transformers import SentenceTransformer
import nltk
from nltk.corpus import stopwords
from nltk.tokenize import word_tokenize
from nltk.stem import SnowballStemmer

from config import Config

logger = logging.getLogger(__name__)

class NewsClusterer:
    def __init__(self):
        # Инициализируем NLTK компоненты
        try:
            nltk.data.find('tokenizers/punkt')
            nltk.data.find('corpora/stopwords')
        except LookupError:
            try:
                nltk.download('punkt')
                nltk.download('stopwords')
            except Exception as e:
                logger.warning(f"Could not download NLTK data: {e}")
        
        # Загружаем модель для эмбеддингов
        self.sentence_model = SentenceTransformer('paraphrase-multilingual-MiniLM-L12-v2')
        
        # Инициализируем стоп-слова и стеммер
        try:
            self.stop_words = set(stopwords.words('russian'))
        except LookupError:
            # Fallback стоп-слова если NLTK данные недоступны
            self.stop_words = set(['это', 'что', 'как', 'для', 'или', 'но', 'в', 'на', 'с', 'по', 'из', 'к', 'от', 'до', 'и', 'а', 'в', 'на', 'с', 'по', 'из', 'к', 'от', 'до', 'за', 'при', 'под', 'над', 'между', 'среди', 'без', 'через', 'около', 'близ', 'далеко', 'тут', 'там', 'здесь', 'где', 'куда', 'откуда', 'когда', 'как', 'почему', 'зачем', 'что', 'кто', 'чей', 'какой', 'который', 'сколько', 'много', 'мало', 'больше', 'меньше', 'все', 'всего', 'каждый', 'любой', 'другой', 'иной', 'сам', 'сама', 'само', 'сами', 'себя', 'себе', 'собой', 'мой', 'моя', 'мое', 'мои', 'твой', 'твоя', 'твое', 'твои', 'его', 'ее', 'их', 'наш', 'наша', 'наше', 'наши', 'ваш', 'ваша', 'ваше', 'ваши', 'один', 'одна', 'одно', 'одни', 'два', 'две', 'три', 'четыре', 'пять', 'шесть', 'семь', 'восемь', 'девять', 'десять'])
        
        self.stop_words.update(['это', 'что', 'как', 'для', 'или', 'но', 'в', 'на', 'с', 'по', 'из', 'к', 'от', 'до'])
        
        try:
            self.stemmer = SnowballStemmer('russian')
        except Exception as e:
            logger.warning(f"Could not initialize Russian stemmer: {e}")
            self.stemmer = None
        
        # Инициализируем TF-IDF векторизатор
        self.tfidf_vectorizer = TfidfVectorizer(
            max_features=1000,
            stop_words=list(self.stop_words),
            ngram_range=(1, 2),
            min_df=2,
            max_df=0.8
        )
    
    async def cluster_messages(self, messages: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Кластеризует сообщения по темам
        
        Args:
            messages: Список сообщений для кластеризации
            
        Returns:
            Список кластеров с сообщениями
        """
        if len(messages) < 3:
            logger.warning("Too few messages for clustering")
            return [{'theme': 'Все новости', 'messages': messages, 'representative': messages[0] if messages else None}]
        
        logger.info(f"Starting clustering of {len(messages)} messages")
        
        # Подготавливаем тексты
        texts = [msg['text'] for msg in messages]
        processed_texts = [self._preprocess_text(text) for text in texts]
        
        # Создаем эмбеддинги
        embeddings = self.sentence_model.encode(processed_texts)
        
        # Определяем оптимальное количество кластеров
        optimal_k = self._find_optimal_clusters(embeddings, max_k=min(Config.MAX_CLUSTERS, len(messages) // 2))
        
        # Выполняем кластеризацию
        if optimal_k > 1:
            clusters = self._perform_clustering(embeddings, optimal_k)
        else:
            # Если оптимальное количество кластеров = 1, используем DBSCAN для поиска выбросов
            clusters = self._perform_dbscan_clustering(embeddings)
        
        # Формируем результат
        result_clusters = self._format_clusters(clusters, messages, processed_texts)
        
        logger.info(f"Created {len(result_clusters)} clusters")
        return result_clusters
    
    def _preprocess_text(self, text: str) -> str:
        """Предобработка текста для кластеризации"""
        # Приводим к нижнему регистру
        text = text.lower()
        
        # Убираем лишние символы
        text = re.sub(r'[^\w\s]', ' ', text)
        
        # Токенизируем
        try:
            tokens = word_tokenize(text, language='russian')
        except Exception:
            # Fallback токенизация без NLTK
            tokens = text.split()
        
        # Убираем стоп-слова и стеммируем
        processed_tokens = []
        for token in tokens:
            if token not in self.stop_words and len(token) > 2:
                if self.stemmer:
                    try:
                        stemmed = self.stemmer.stem(token)
                        processed_tokens.append(stemmed)
                    except Exception:
                        processed_tokens.append(token)
                else:
                    processed_tokens.append(token)
        
        return ' '.join(processed_tokens)
    
    def _find_optimal_clusters(self, embeddings: np.ndarray, max_k: int) -> int:
        """Находит оптимальное количество кластеров с помощью метода локтя"""
        if len(embeddings) <= 2:
            return 1
        
        max_k = min(max_k, len(embeddings) - 1)
        if max_k < 2:
            return 1
        
        inertias = []
        k_range = range(2, max_k + 1)
        
        for k in k_range:
            kmeans = KMeans(n_clusters=k, random_state=42, n_init=10)
            kmeans.fit(embeddings)
            inertias.append(kmeans.inertia_)
        
        # Вычисляем "локоть" - точку максимального изгиба
        if len(inertias) < 2:
            return 2
        
        # Вычисляем вторые производные для нахождения локтя
        second_derivatives = []
        for i in range(1, len(inertias) - 1):
            second_deriv = inertias[i-1] - 2*inertias[i] + inertias[i+1]
            second_derivatives.append(second_deriv)
        
        if second_derivatives:
            elbow_k = k_range[second_derivatives.index(max(second_derivatives)) + 1]
            return elbow_k
        
        return min(3, max_k)
    
    def _perform_clustering(self, embeddings: np.ndarray, n_clusters: int) -> np.ndarray:
        """Выполняет K-means кластеризацию"""
        kmeans = KMeans(n_clusters=n_clusters, random_state=42, n_init=10)
        clusters = kmeans.fit_predict(embeddings)
        return clusters
    
    def _perform_dbscan_clustering(self, embeddings: np.ndarray) -> np.ndarray:
        """Выполняет DBSCAN кластеризацию для поиска выбросов"""
        # Вычисляем оптимальный eps на основе среднего расстояния до k ближайших соседей
        from sklearn.neighbors import NearestNeighbors
        
        k = min(4, len(embeddings) - 1)
        if k < 2:
            return np.zeros(len(embeddings))
        
        nbrs = NearestNeighbors(n_neighbors=k).fit(embeddings)
        distances, indices = nbrs.kneighbors(embeddings)
        
        # Берем k-е расстояние (образно говоря, расстояние до k-го ближайшего соседа)
        k_distances = distances[:, -1]
        k_distances = np.sort(k_distances)
        
        # Используем метод локтя для определения eps
        if len(k_distances) > 5:
            # Берем 90-й процентиль как eps
            eps = np.percentile(k_distances, 90)
        else:
            eps = k_distances[-1] * 0.5
        
        dbscan = DBSCAN(eps=eps, min_samples=2)
        clusters = dbscan.fit_predict(embeddings)
        
        # Преобразуем выбросы (-1) в отдельный кластер
        clusters[clusters == -1] = clusters.max() + 1
        
        return clusters
    
    def _format_clusters(self, cluster_labels: np.ndarray, messages: List[Dict[str, Any]], processed_texts: List[str]) -> List[Dict[str, Any]]:
        """Форматирует результаты кластеризации"""
        clusters_dict = {}
        
        # Группируем сообщения по кластерам
        for i, cluster_id in enumerate(cluster_labels):
            if cluster_id not in clusters_dict:
                clusters_dict[cluster_id] = []
            
            clusters_dict[cluster_id].append({
                'message': messages[i],
                'processed_text': processed_texts[i],
                'index': i
            })
        
        # Формируем результат
        result_clusters = []
        for cluster_id, cluster_messages in clusters_dict.items():
            if len(cluster_messages) < Config.MIN_CLUSTER_SIZE:
                # Слишком маленький кластер - добавляем к ближайшему большому
                if result_clusters:
                    result_clusters[0]['messages'].extend([msg['message'] for msg in cluster_messages])
                else:
                    result_clusters.append({
                        'theme': 'Разное',
                        'messages': [msg['message'] for msg in cluster_messages],
                        'representative': cluster_messages[0]['message']
                    })
                continue
            
            # Определяем тему кластера
            theme = self._determine_cluster_theme(cluster_messages)
            
            # Выбираем репрезентативное сообщение
            representative = self._select_representative_message(cluster_messages)
            
            result_clusters.append({
                'theme': theme,
                'messages': [msg['message'] for msg in cluster_messages],
                'representative': representative
            })
        
        # Сортируем кластеры по количеству сообщений
        result_clusters.sort(key=lambda x: len(x['messages']), reverse=True)
        
        return result_clusters
    
    def _determine_cluster_theme(self, cluster_messages: List[Dict[str, Any]]) -> str:
        """Определяет тему кластера на основе ключевых слов"""
        # Собираем все тексты кластера (используем оригинальные тексты, не обработанные)
        all_texts = ' '.join([msg['message']['text'] for msg in cluster_messages])
        
        # Создаем TF-IDF векторы для кластера
        try:
            tfidf_matrix = self.tfidf_vectorizer.fit_transform([all_texts])
            feature_names = self.tfidf_vectorizer.get_feature_names_out()
            
            # Получаем топ ключевых слов
            scores = tfidf_matrix.toarray()[0]
            top_indices = np.argsort(scores)[-10:][::-1]  # Берем больше слов
            top_words = [feature_names[i] for i in top_indices if scores[i] > 0]
            
            if top_words:
                # Формируем тему из ключевых слов (берем 3-5 самых важных)
                # Фильтруем слишком короткие слова
                meaningful_words = [w for w in top_words[:5] if len(w) > 3]
                if meaningful_words:
                    # Создаем более читаемое название темы
                    if len(meaningful_words) >= 3:
                        theme = f"{meaningful_words[0].title()}, {meaningful_words[1].title()}, {meaningful_words[2].title()}"
                    elif len(meaningful_words) == 2:
                        theme = f"{meaningful_words[0].title()} и {meaningful_words[1].title()}"
                    else:
                        theme = meaningful_words[0].title()
                    return theme
            
        except Exception as e:
            logger.warning(f"Error determining cluster theme: {e}")
        
        # Fallback: пытаемся извлечь тему из первого предложения первого сообщения
        try:
            first_message = cluster_messages[0]['message']['text']
            # Берем первые 50 слов и пытаемся найти ключевые слова
            words = first_message.split()[:50]
            # Ищем существительные (слова с большой буквы или длинные слова)
            important_words = [w.strip('.,!?;:') for w in words if len(w) > 4 and w[0].isupper()]
            if important_words:
                return f"{important_words[0]} и связанные события"
        except:
            pass
        
        # Последний fallback: используем количество сообщений как часть темы
        return f"Разные новости ({len(cluster_messages)} сообщений)"
    
    def _select_representative_message(self, cluster_messages: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Выбирает репрезентативное сообщение для кластера"""
        if not cluster_messages:
            return None
        
        # Выбираем сообщение с наибольшим количеством просмотров и пересылок
        best_message = None
        best_score = -1
        
        for msg_data in cluster_messages:
            message = msg_data['message']
            score = (
                message.get('views', 0) * 0.7 +
                message.get('forwards', 0) * 1.5 +
                message.get('replies', 0) * 1.0
            )
            
            if score > best_score:
                best_score = score
                best_message = message
        
        return best_message or cluster_messages[0]['message']
