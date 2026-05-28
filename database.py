import sqlite3
import os
from datetime import datetime
from typing import Optional, List, Dict
from config import DATABASE_URL

DB_PATH = DATABASE_URL.replace("sqlite:///", "")

def get_connection():
    """Получить подключение к БД"""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    """Инициализация БД"""
    conn = get_connection()
    cursor = conn.cursor()
    
    # Таблица пользователей
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER UNIQUE NOT NULL,
            username TEXT,
            balance REAL DEFAULT 1000,
            total_won REAL DEFAULT 0,
            total_lost REAL DEFAULT 0,
            games_played INTEGER DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    
    # Таблица истории игр
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS game_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            game_type TEXT NOT NULL,
            bet_amount REAL NOT NULL,
            result TEXT NOT NULL,
            payout REAL NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(user_id) REFERENCES users(user_id)
        )
    """)
    
    # Таблица объявлений
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS announcements (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            message TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    
    conn.commit()
    conn.close()

# Инициализируем БД при импорте
init_db()

# ===== ФУНКЦИИ ПОЛЬЗОВАТЕЛЕЙ =====

def get_user(user_id: int) -> Dict:
    """Получить пользователя или создать нового"""
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute("SELECT * FROM users WHERE user_id = ?", (user_id,))
    user = cursor.fetchone()
    
    if not user:
        cursor.execute("""
            INSERT INTO users (user_id, balance)
            VALUES (?, 1000)
        """, (user_id,))
        conn.commit()
        cursor.execute("SELECT * FROM users WHERE user_id = ?", (user_id,))
        user = cursor.fetchone()
    
    conn.close()
    return dict(user) if user else None

def update_balance(user_id: int, amount: float):
    """Обновить баланс пользователя"""
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute("""
        UPDATE users SET balance = balance + ? WHERE user_id = ?
    """, (amount, user_id))
    
    conn.commit()
    conn.close()

def set_balance(user_id: int, amount: float):
    """Установить точный баланс"""
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute("""
        UPDATE users SET balance = ? WHERE user_id = ?
    """, (amount, user_id))
    
    conn.commit()
    conn.close()

def update_username(user_id: int, username: str):
    """Обновить имя пользователя"""
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute("""
        UPDATE users SET username = ? WHERE user_id = ?
    """, (username, user_id))
    
    conn.commit()
    conn.close()

# ===== ФУНКЦИИ ИГР =====

def record_game(user_id: int, game_type: str, bet: float, result: str, payout: float):
    """Записать результат игры"""
    conn = get_connection()
    cursor = conn.cursor()
    
    # Записываем историю
    cursor.execute("""
        INSERT INTO game_history (user_id, game_type, bet_amount, result, payout)
        VALUES (?, ?, ?, ?, ?)
    """, (user_id, game_type, bet, result, payout))
    
    # Обновляем статистику пользователя
    if result == "win":
        cursor.execute("""
            UPDATE users SET 
                games_played = games_played + 1,
                total_won = total_won + ?
            WHERE user_id = ?
        """, (payout, user_id))
    else:
        cursor.execute("""
            UPDATE users SET 
                games_played = games_played + 1,
                total_lost = total_lost + ?
            WHERE user_id = ?
        """, (bet, user_id))
    
    conn.commit()
    conn.close()

def get_game_history(user_id: int, limit: int = 10) -> List[Dict]:
    """Получить историю игр пользователя"""
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute("""
        SELECT * FROM game_history 
        WHERE user_id = ? 
        ORDER BY created_at DESC 
        LIMIT ?
    """, (user_id, limit))
    
    games = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return games

# ===== ФУНКЦИИ АДМИНА =====

def get_all_users(limit: int = None) -> List[Dict]:
    """Получить всех пользователей"""
    conn = get_connection()
    cursor = conn.cursor()
    
    if limit:
        cursor.execute("""
            SELECT * FROM users 
            ORDER BY balance DESC 
            LIMIT ?
        """, (limit,))
    else:
        cursor.execute("SELECT * FROM users ORDER BY balance DESC")
    
    users = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return users

def get_stats() -> Dict:
    """Получить глобальную статистику"""
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute("SELECT COUNT(*) as count FROM users")
    total_users = cursor.fetchone()['count']
    
    cursor.execute("SELECT COUNT(*) as count FROM game_history")
    total_games = cursor.fetchone()['count']
    
    cursor.execute("SELECT SUM(balance) as sum FROM users")
    total_balance = cursor.fetchone()['sum'] or 0
    
    cursor.execute("SELECT SUM(total_won) as sum FROM users")
    total_won = cursor.fetchone()['sum'] or 0
    
    cursor.execute("SELECT SUM(total_lost) as sum FROM users")
    total_lost = cursor.fetchone()['sum'] or 0
    
    conn.close()
    
    return {
        "total_users": total_users,
        "total_games": total_games,
        "total_balance": total_balance,
        "total_won": total_won,
        "total_lost": total_lost
    }

def get_game_stats() -> Dict[str, Dict]:
    """Получить статистику по типам игр"""
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute("""
        SELECT 
            game_type,
            COUNT(*) as total,
            SUM(CASE WHEN result = 'win' THEN 1 ELSE 0 END) as wins,
            SUM(bet_amount) as total_bet,
            SUM(payout) as total_payout
        FROM game_history
        GROUP BY game_type
    """)
    
    stats = {}
    for row in cursor.fetchall():
        row_dict = dict(row)
        game_type = row_dict['game_type']
        stats[game_type] = {
            'total': row_dict['total'],
            'wins': row_dict['wins'],
            'losses': row_dict['total'] - row_dict['wins'],
            'total_bet': row_dict['total_bet'],
            'total_payout': row_dict['total_payout'],
            'house_edge': row_dict['total_bet'] - row_dict['total_payout']
        }
    
    conn.close()
    return stats

def add_bonus(user_id: int, amount: float):
    """Добавить бонус пользователю"""
    update_balance(user_id, amount)

def broadcast_announcement(message: str):
    """Сохранить объявление"""
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute("""
        INSERT INTO announcements (message)
        VALUES (?)
    """, (message,))
    
    conn.commit()
    conn.close()
