#!/usr/bin/env python3
"""
Простой запуск бота
Можно использовать этот файл или запускать main.py напрямую
"""

import sys
from main import main

if __name__ == '__main__':
    try:
        main()
    except KeyboardInterrupt:
        print("\n👋 Бот остановлен")
        sys.exit(0)
    except Exception as e:
        print(f"❌ Ошибка при запуске бота: {e}")
        sys.exit(1)
