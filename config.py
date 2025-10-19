import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    # Telegram Bot Configuration
    TELEGRAM_BOT_TOKEN = os.getenv('TELEGRAM_BOT_TOKEN')
    
    # Telegram API Configuration (for collecting messages)
    TELEGRAM_API_ID = os.getenv('TELEGRAM_API_ID')
    TELEGRAM_API_HASH = os.getenv('TELEGRAM_API_HASH')
    
    # OpenRouter LLM Configuration
    OPENROUTER_API_KEY = os.getenv('OPENROUTER_API_KEY')
    OPENROUTER_MODEL = os.getenv('OPENROUTER_MODEL', 'qwen/qwen-2.5-72b-instruct')
    OPENROUTER_BASE_URL = 'https://openrouter.ai/api/v1'
    
    # TTS Configuration
    TTS_LANGUAGE = os.getenv('TTS_LANGUAGE', 'ru')
    TTS_SLOW = os.getenv('TTS_SLOW', 'False').lower() == 'true'
    
    # File paths
    AUDIO_DIR = 'audio'
    TEMP_DIR = 'temp'
    
    # Clustering settings
    MAX_CLUSTERS = 10
    MIN_CLUSTER_SIZE = 3
    
    @classmethod
    def validate(cls):
        """Validate required configuration"""
        required_vars = [
            'TELEGRAM_BOT_TOKEN',
            'TELEGRAM_API_ID', 
            'TELEGRAM_API_HASH',
            'OPENROUTER_API_KEY'
        ]
        
        missing_vars = []
        for var in required_vars:
            if not getattr(cls, var):
                missing_vars.append(var)
        
        if missing_vars:
            raise ValueError(f"Missing required environment variables: {', '.join(missing_vars)}")
        
        return True
