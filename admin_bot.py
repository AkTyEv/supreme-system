#!/usr/bin/env python3
"""Админ-панель для управления казино"""

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, MessageHandler, filters, ContextTypes
import logging
from config import ADMIN_BOT_TOKEN, ADMIN_IDS
from database import get_all_users, get_stats, get_game_stats, add_bonus, get_user

# Логирование
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

class AdminBot:
    def __init__(self):
        self.app = Application.builder().token(ADMIN_BOT_TOKEN).build()
        self.setup_handlers()
    
    def setup_handlers(self):
        """Настройка обработчиков команд"""
        self.app.add_handler(CommandHandler("start", self.start))
        self.app.add_handler(CommandHandler("admin", self.admin_menu))
        self.app.add_handler(CommandHandler("stats", self.global_stats))
        self.app.add_handler(CommandHandler("users", self.list_users))
        self.app.add_handler(CommandHandler("broadcast", self.broadcast))
        
        self.app.add_handler(CallbackQueryHandler(self.admin_panel, pattern="^admin_panel$"))
        self.app.add_handler(CallbackQueryHandler(self.manage_users, pattern="^manage_users$"))
        self.app.add_handler(CallbackQueryHandler(self.game_analytics, pattern="^analytics$"))
        self.app.add_handler(CallbackQueryHandler(self.settings, pattern="^settings$"))
    
    def is_admin(self, user_id: int) -> bool:
        """Проверка, является ли пользователь администратором"""
        return user_id in ADMIN_IDS
    
    async def start(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Команда /start для админа"""
        if not self.is_admin(update.effective_user.id):
            await update.message.reply_text("❌ У вас нет доступа к админ-панели!")
            return
        
        text = """
🛡️ *АДМИН-ПАНЕЛЬ КАЗИНО*

Добро пожаловать в систему управления казино!

Выберите действие:
        """
        
        keyboard = [
            [InlineKeyboardButton("📊 Статистика", callback_data="analytics")],
            [InlineKeyboardButton("👥 Управление пользователями", callback_data="manage_users")],
            [InlineKeyboardButton("⚙️ Настройки", callback_data="settings")],
        ]
        
        reply_markup = InlineKeyboardMarkup(keyboard)
        await update.message.reply_text(text, reply_markup=reply_markup, parse_mode="Markdown")
    
    async def admin_menu(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Администраторское меню"""
        if not self.is_admin(update.effective_user.id):
            await update.message.reply_text("❌ Нет доступа!")
            return
        
        await self.start(update, context)
    
    async def admin_panel(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Панель администратора"""
        if not self.is_admin(update.effective_user.id):
            await update.callback_query.answer("❌ Нет доступа!", show_alert=True)
            return
        
        await self.start(update, context)
    
    async def global_stats(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Глобальная статистика"""
        if not self.is_admin(update.effective_user.id):
            await update.message.reply_text("❌ Нет доступа!")
            return
        
        stats = get_stats()
        game_stats = get_game_stats()
        
        stats_text = f"""
📊 *ГЛОБАЛЬНАЯ СТАТИСТИКА*

👥 Всего пользователей: *{stats['total_users']}*
🎮 Всего игр сыграно: *{stats['total_games']}*

💰 Статистика балансов:
  • Общий баланс: *{stats['total_balance']:.2f}* 💰
  • Всего выиграно: *{stats['total_won']:.2f}* 💰
  • Всего проиграно: *{stats['total_lost']:.2f}* 💰

🎲 По типам игр:
        """
        
        for game_type, info in game_stats.items():
            win_rate = (info['wins'] / info['total'] * 100) if info['total'] > 0 else 0
            stats_text += f"\n  *{game_type.upper()}*: {info['total']} игр (Побед: {info['wins']}, {win_rate:.1f}%)"
        
        await update.message.reply_text(stats_text, parse_mode="Markdown")
    
    async def game_analytics(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Аналитика игр"""
        if not self.is_admin(update.effective_user.id):
            await update.callback_query.answer("❌ Нет доступа!", show_alert=True)
            return
        
        db = SessionLocal()
        
        # Статистика по играм
        games_info = {}
        all_games = db.query(GameHistory).all()
        
        for game in all_games:
            if game.game_type not in games_info:
                games_info[game.game_type] = {
                    "total": 0,
                    "wins": 0,
                    "losses": 0,
                    "total_bet": 0,
                    "total_payout": 0
                }
            
            games_info[game.game_type]["total"] += 1
            games_info[game.game_type]["total_bet"] += game.bet_amount
            games_info[game.game_type]["total_payout"] += game.payout
            
            if game.result == "win":
                games_info[game.game_type]["wins"] += 1
            else:
                games_info[game.game_type]["losses"] += 1
        
        db.close()
        
        analytics_text = "*📈 АНАЛИТИКА ИГР*\n\n"
        
        for game_type, info in games_info.items():
            house_edge = info["total_bet"] - info["total_payout"]
            win_rate = (info["wins"] / info["total"] * 100) if info["total"] > 0 else 0
            
            analytics_text += f"""
*{game_type.upper()}*
Сыграно: {info['total']}
Побед: {info['wins']} ({win_rate:.1f}%)
Общие ставки: {info['total_bet']} 💰
Выплачено: {info['total_payout']} 💰
Прибыль дома: {house_edge} 💰

"""
        
        await update.callback_query.edit_message_text(
            analytics_text,
            parse_mode="Markdown"
        )
    
    async def list_users(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Список пользователей"""
        if not self.is_admin(update.effective_user.id):
            await update.message.reply_text("❌ Нет доступа!")
            return
        
        users = get_all_users(limit=20)
        
        if not users:
            await update.message.reply_text("Пользователей не найдено.")
            return
        
        users_text = "*👥 ТОП 20 ПОЛЬЗОВАТЕЛЕЙ*\n\n"
        
        for i, user in enumerate(users, 1):
            users_text += f"{i}. ID: {user['user_id']} | @{user['username'] or 'N/A'}\n"
            users_text += f"   Баланс: {user['balance']:.2f} 💰\n"
            users_text += f"   Игр: {user['games_played']} | Выиграно: {user['total_won']:.2f}\n\n"
        
        await update.message.reply_text(users_text, parse_mode="Markdown")
    
    async def manage_users(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Управление пользователями"""
        if not self.is_admin(update.effective_user.id):
            await update.callback_query.answer("❌ Нет доступа!", show_alert=True)
            return
        
        text = "*👥 УПРАВЛЕНИЕ ПОЛЬЗОВАТЕЛЯМИ*\n\nВыберите действие:"
        
        keyboard = [
            [InlineKeyboardButton("📋 Список пользователей", callback_data="user_list")],
            [InlineKeyboardButton("💰 Выдать бонус пользователю", callback_data="give_bonus")],
            [InlineKeyboardButton("🚫 Заблокировать пользователя", callback_data="ban_user")],
            [InlineKeyboardButton("◀️ Назад", callback_data="admin_panel")],
        ]
        
        reply_markup = InlineKeyboardMarkup(keyboard)
        await update.callback_query.edit_message_text(text, reply_markup=reply_markup, parse_mode="Markdown")
    
    async def broadcast(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Рассылка сообщения всем пользователям (планируется)"""
        if not self.is_admin(update.effective_user.id):
            await update.message.reply_text("❌ Нет доступа!")
            return
        
        await update.message.reply_text("📢 Функция рассылки находится в разработке.")
    
    async def settings(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Настройки казино"""
        if not self.is_admin(update.effective_user.id):
            await update.callback_query.answer("❌ Нет доступа!", show_alert=True)
            return
        
        text = "*⚙️ НАСТРОЙКИ КАЗИНО*\n\nВыберите:"
        
        keyboard = [
            [InlineKeyboardButton("💰 Начальный баланс", callback_data="set_initial_balance")],
            [InlineKeyboardButton("🎰 Коэффициенты выплат", callback_data="set_multipliers")],
            [InlineKeyboardButton("◀️ Назад", callback_data="admin_panel")],
        ]
        
        reply_markup = InlineKeyboardMarkup(keyboard)
        await update.callback_query.edit_message_text(text, reply_markup=reply_markup, parse_mode="Markdown")
    
    def run(self):
        """Запуск админ-бота"""
        logger.info("Запуск админ-бота...")
        self.app.run_polling()

if __name__ == '__main__':
    bot = AdminBot()
    bot.run()
