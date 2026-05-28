import os
from dotenv import load_dotenv

load_dotenv()

# Токены ботов
MAIN_BOT_TOKEN = os.getenv('MAIN_BOT_TOKEN', 'YOUR_MAIN_BOT_TOKEN')
ADMIN_BOT_TOKEN = os.getenv('ADMIN_BOT_TOKEN', 'YOUR_ADMIN_BOT_TOKEN')

# Настройки БД
DATABASE_URL = os.getenv('DATABASE_URL', 'sqlite:///casino.db')

# Админы
ADMIN_IDS = [int(x) for x in os.getenv('ADMIN_IDS', '0').split(',') if x]

# Начальный баланс
INITIAL_BALANCE = 1000

# Коэффициенты выплат
ROULETTE_RED_BLACK_MULTIPLIER = 2
ROULETTE_EVEN_ODD_MULTIPLIER = 2
COIN_MULTIPLIER = 2
DICE_MULTIPLIER = 6
BLACKJACK_MULTIPLIER = 2.5
SLOTS_MULTIPLIER = 5
