#!/usr/bin/env python3
"""Основной бот с казино играми"""

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, ReplyKeyboardMarkup, KeyboardButton
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, MessageHandler, filters, ContextTypes, ConversationHandler
from telegram.constants import ChatAction
import logging
from config import MAIN_BOT_TOKEN, INITIAL_BALANCE
from database import get_user, update_balance, record_game
from games import RouletteGame, CoinGame, DiceGame, BlackjackGame, SlotsGame

# Логирование
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# Состояния для ConversationHandler
CHOOSING_GAME, BETTING, ROULETTE_BET_TYPE, COIN_BET, DICE_BET_TYPE = range(5)

class CasinoBot:
    def __init__(self):
        self.app = Application.builder().token(MAIN_BOT_TOKEN).build()
        self.setup_handlers()
    
    def setup_handlers(self):
        """Настройка обработчиков команд"""
        self.app.add_handler(CommandHandler("start", self.start))
        self.app.add_handler(CommandHandler("menu", self.menu))
        self.app.add_handler(CommandHandler("balance", self.balance))
        self.app.add_handler(CommandHandler("stats", self.stats))
        
        # Roulette handlers
        self.app.add_handler(CallbackQueryHandler(self.roulette_start, pattern="^roulette$"))
        self.app.add_handler(CallbackQueryHandler(self.roulette_bet_type, pattern="^roulette_type"))
        self.app.add_handler(MessageHandler(filters.Regex("^[0-9]+$"), self.roulette_bet_amount))
        
        # Coin handlers
        self.app.add_handler(CallbackQueryHandler(self.coin_start, pattern="^coin$"))
        self.app.add_handler(CallbackQueryHandler(self.coin_play, pattern="^coin_"))
        
        # Dice handlers
        self.app.add_handler(CallbackQueryHandler(self.dice_start, pattern="^dice$"))
        self.app.add_handler(CallbackQueryHandler(self.dice_play, pattern="^dice_"))
        
        # Blackjack handlers
        self.app.add_handler(CallbackQueryHandler(self.blackjack_start, pattern="^blackjack$"))
        
        # Slots handlers
        self.app.add_handler(CallbackQueryHandler(self.slots_play, pattern="^slots"))
        
        # Callback handlers
        self.app.add_handler(CallbackQueryHandler(self.menu, pattern="^menu$"))
    
    async def start(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Команда /start"""
        user_id = update.effective_user.id
        username = update.effective_user.username or update.effective_user.first_name
        
        user = get_user(user_id)
        
        welcome_text = f"""
🎰 *Добро пожаловать в Казино!* 🎰

Привет, {username}! 

Я казино-бот с различными играми:
• 🎡 Американская рулетка
• 🪙 Монета
• 🎲 Кости
• 🃏 Блэкджек (21)
• 🎰 Слот-машина

Ваш текущий баланс: *{user['balance']}* монет 💰

Нажмите /menu для начала!
        """
        
        await update.message.reply_text(welcome_text, parse_mode="Markdown")
    
    async def menu(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Главное меню"""
        user_id = update.effective_user.id
        user = get_user(user_id)
        
        menu_text = f"""
🎮 *ГЛАВНОЕ МЕНЮ*

Ваш баланс: *{user['balance']}* 💰

Выберите игру:
        """
        
        keyboard = [
            [InlineKeyboardButton("🎡 Рулетка", callback_data="roulette")],
            [InlineKeyboardButton("🪙 Монета", callback_data="coin")],
            [InlineKeyboardButton("🎲 Кости", callback_data="dice")],
            [InlineKeyboardButton("🃏 Блэкджек", callback_data="blackjack")],
            [InlineKeyboardButton("🎰 Слоты", callback_data="slots_start")],
            [InlineKeyboardButton("📊 Статистика", callback_data="stats_btn")],
        ]
        
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        if update.callback_query:
            await update.callback_query.edit_message_text(
                menu_text,
                reply_markup=reply_markup,
                parse_mode="Markdown"
            )
        else:
            await update.message.reply_text(
                menu_text,
                reply_markup=reply_markup,
                parse_mode="Markdown"
            )
    
    async def balance(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Команда /balance"""
        user_id = update.effective_user.id
        user = get_user(user_id)
        
        text = f"💰 *Ваш баланс: {user['balance']}* монет"
        await update.message.reply_text(text, parse_mode="Markdown")
    
    async def stats(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Команда /stats"""
        user_id = update.effective_user.id
        user = get_user(user_id)
        
        won_ratio = ((user['total_won'] / (user['total_won'] + user['total_lost'])) * 100 
                     if (user['total_won'] + user['total_lost']) > 0 else 0)
        
        text = f"""
📊 *СТАТИСТИКА*

Игр сыграно: *{user['games_played']}*
Выиграно: *{user['total_won']}* 💰
Проиграно: *{user['total_lost']}* 💸
Процент побед: *{won_ratio:.1f}%*
Текущий баланс: *{user['balance']}* 💰
        """
        
        await update.message.reply_text(text, parse_mode="Markdown")
    
    # ===== РУЛЕТКА =====
    async def roulette_start(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Начало игры в рулетку"""
        text = """
🎡 *АМЕРИКАНСКАЯ РУЛЕТКА*

Выберите тип ставки:
• 🔴 Красное
• ⚫ Чёрное
• 👬 Чётное
• 👭 Нечётное
• 🎯 На номер (0-36)
        """
        
        keyboard = [
            [InlineKeyboardButton("🔴 Красное", callback_data="roulette_type_red"),
             InlineKeyboardButton("⚫ Чёрное", callback_data="roulette_type_black")],
            [InlineKeyboardButton("👬 Чётное", callback_data="roulette_type_even"),
             InlineKeyboardButton("👭 Нечётное", callback_data="roulette_type_odd")],
            [InlineKeyboardButton("🎯 На номер", callback_data="roulette_type_number")],
            [InlineKeyboardButton("◀️ Меню", callback_data="menu")],
        ]
        
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await update.callback_query.edit_message_text(
            text,
            reply_markup=reply_markup,
            parse_mode="Markdown"
        )
    
    async def roulette_bet_type(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Выбор типа ставки в рулетке"""
        query = update.callback_query
        bet_type = query.data.split("_", 2)[2]
        
        context.user_data['roulette_bet_type'] = bet_type
        
        user_id = update.effective_user.id
        user = get_user(user_id)
        
        if bet_type == "number":
            text = f"🎯 Введите номер (0-36):\n\nВаш баланс: {user['balance']} 💰"
        else:
            type_names = {
                "red": "🔴 Красное",
                "black": "⚫ Чёрное",
                "even": "👬 Чётное",
                "odd": "👭 Нечётное"
            }
            text = f"Ставка на {type_names.get(bet_type, bet_type)}.\n\nВведите размер ставки:\n\nВаш баланс: {user['balance']} 💰"
        
        await query.edit_message_text(text)
    
    async def roulette_bet_amount(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Размер ставки в рулетке"""
        user_id = update.effective_user.id
        user = get_user(user_id)
        
        try:
            amount = int(update.message.text)
        except ValueError:
            await update.message.reply_text("❌ Введите корректное число!")
            return
        
        if amount <= 0:
            await update.message.reply_text("❌ Ставка должна быть больше 0!")
            return
        
        if amount > user['balance']:
            await update.message.reply_text("❌ Недостаточно средств!")
            return
        
        # Спин рулетки
        await update.message.chat.send_action(ChatAction.TYPING)
        
        number = RouletteGame.spin()
        bet_type = context.user_data.get('roulette_bet_type')
        
        # Проверка выигрыша
        if RouletteGame.check_bet(number, bet_type if bet_type != "number" else f"number_{number}"):
            multiplier = RouletteGame.get_multiplier(bet_type)
            payout = amount * multiplier
            update_balance(user_id, payout)
            record_game(user_id, "roulette", amount, "win", payout)
            
            result_text = f"""
🎡 *РУЛЕТКА*

Номер: *{number}*
Ставка: *{amount}* 💰
Результат: ✅ *ВЫИГРЫШ!*
Выплата: *{payout}* 💰
            """
        else:
            update_balance(user_id, -amount)
            record_game(user_id, "roulette", amount, "lose", 0)
            
            result_text = f"""
🎡 *РУЛЕТКА*

Номер: *{number}*
Ставка: *{amount}* 💰
Результат: ❌ *ПРОИГРЫШ*
            """
        
        user = get_user(user_id)
        result_text += f"\n\nВаш баланс: *{user['balance']}* 💰"
        
        keyboard = [
            [InlineKeyboardButton("🎮 Ещё игру", callback_data="roulette")],
            [InlineKeyboardButton("◀️ Меню", callback_data="menu")],
        ]
        
        reply_markup = InlineKeyboardMarkup(keyboard)
        await update.message.reply_text(result_text, reply_markup=reply_markup, parse_mode="Markdown")
    
    # ===== МОНЕТА =====
    async def coin_start(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Начало игры в монету"""
        text = """
🪙 *МОНЕТА*

Выберите:
        """
        
        keyboard = [
            [InlineKeyboardButton("🪙 Орёл", callback_data="coin_heads"),
             InlineKeyboardButton("🪙 Решка", callback_data="coin_tails")],
            [InlineKeyboardButton("◀️ Меню", callback_data="menu")],
        ]
        
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await update.callback_query.edit_message_text(
            text,
            reply_markup=reply_markup,
            parse_mode="Markdown"
        )
    
    async def coin_play(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Игра в монету"""
        query = update.callback_query
        choice = query.data.split("_")[1]
        
        user_id = update.effective_user.id
        user = get_user(user_id)
        
        # Запрос размера ставки
        context.user_data['coin_choice'] = choice
        await query.edit_message_text(f"Введите размер ставки (максимум {user['balance']})")
    
    # ===== КОСТИ =====
    async def dice_start(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Начало игры в кости"""
        text = """
🎲 *КОСТИ*

Выберите ставку:
        """
        
        keyboard = [
            [InlineKeyboardButton("👬 Чётная", callback_data="dice_even"),
             InlineKeyboardButton("👭 Нечётная", callback_data="dice_odd")],
            [InlineKeyboardButton("⬆️ Больше 7", callback_data="dice_over_7"),
             InlineKeyboardButton("⬇️ Меньше 7", callback_data="dice_under_7")],
            [InlineKeyboardButton("◀️ Меню", callback_data="menu")],
        ]
        
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await update.callback_query.edit_message_text(
            text,
            reply_markup=reply_markup,
            parse_mode="Markdown"
        )
    
    async def dice_play(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Игра в кости"""
        query = update.callback_query
        bet_type = query.data.replace("dice_", "")
        
        user_id = update.effective_user.id
        user = get_user(user_id)
        
        context.user_data['dice_bet_type'] = bet_type
        await query.edit_message_text(f"Введите размер ставки (максимум {user['balance']}):")
    
    # ===== БЛЭКДЖЕК =====
    async def blackjack_start(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Начало игры в блэкджек"""
        text = """
🃏 *БЛЭКДЖЕК (21)*

Введите размер ставки:
        """
        
        await update.callback_query.edit_message_text(text)
    
    # ===== СЛОТЫ =====
    async def slots_play(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Игра в слоты"""
        user_id = update.effective_user.id
        user = get_user(user_id)
        
        query = update.callback_query
        
        if "start" in query.data:
            # Запрос размера ставки
            await query.edit_message_text(f"Введите размер ставки (максимум {user.balance}):")
            context.user_data['playing_slots'] = True
        else:
            # Игра
            try:
                amount = int(query.data.split("_")[1])
            except (ValueError, IndexError):
                await query.answer("❌ Ошибка!")
                return
            
            if amount > user.balance:
                await query.answer("❌ Недостаточно средств!", show_alert=True)
                return
            
            await query.edit_message_text("🎰 Вращение слотов...")
            
            symbols = SlotsGame.spin()
            result = SlotsGame.check_result(symbols)
            multiplier = SlotsGame.get_multiplier(result)
            
            symbols_text = " ".join(symbols)
            
            if multiplier > 0:
                payout = amount * multiplier
                update_balance(user_id, payout)
                record_game(user_id, "slots", amount, "win", payout)
                
                result_text = f"""
🎰 *СЛОТЫ*

{symbols_text}

Результат: ✅ *ВЫИГРЫШ!*
Выплата: *{payout}* 💰
                """
            else:
                update_balance(user_id, -amount)
                record_game(user_id, "slots", amount, "lose", 0)
                
                result_text = f"""
🎰 *СЛОТЫ*

{symbols_text}

Результат: ❌ *ПРОИГРЫШ*
                """
            
            user = get_user(user_id)
            result_text += f"\n\nВаш баланс: *{user.balance}* 💰"
            
            keyboard = [
                [InlineKeyboardButton("🎮 Ещё игру", callback_data="slots_start")],
                [InlineKeyboardButton("◀️ Меню", callback_data="menu")],
            ]
            
            reply_markup = InlineKeyboardMarkup(keyboard)
            await query.edit_message_text(result_text, reply_markup=reply_markup, parse_mode="Markdown")
    
    def run(self):
        """Запуск бота"""
        logger.info("Запуск основного бота...")
        self.app.run_polling()

if __name__ == '__main__':
    bot = CasinoBot()
    bot.run()
