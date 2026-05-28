"""
WSGI приложение для Google Cloud App Engine
Нужно для запуска как веб-сервиса
"""

import os
import sys
import logging

# Добавляем текущую директорию в путь
sys.path.insert(0, os.path.dirname(__file__))

# Импортируем функцию запуска бота
from main_bot import CasinoBot
from admin_bot import AdminBot
import threading

# Логирование
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Создаем приложение Flask (нужно для App Engine)
from flask import Flask

app = Flask(__name__)

# Флаг для запуска ботов
bots_started = False

@app.route('/')
def hello():
    return 'Casino Bot is running!', 200

@app.route('/health')
def health():
    return 'OK', 200

def start_bots():
    """Запуск ботов в отдельных потоках"""
    global bots_started
    if bots_started:
        return
    
    bots_started = True
    
    # Запуск основного бота
    casino_bot = CasinoBot()
    bot_thread = threading.Thread(target=casino_bot.run, daemon=True)
    bot_thread.start()
    logger.info("Основной бот запущен")
    
    # Запуск админ-бота
    admin_bot = AdminBot()
    admin_thread = threading.Thread(target=admin_bot.run, daemon=True)
    admin_thread.start()
    logger.info("Админ-бот запущен")

# Запуск ботов при старте
if __name__ != '__main__':
    start_bots()

if __name__ == '__main__':
    start_bots()
    app.run(host='0.0.0.0', port=8080)
