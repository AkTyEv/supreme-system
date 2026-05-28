import random
from config import (
    ROULETTE_RED_BLACK_MULTIPLIER, ROULETTE_EVEN_ODD_MULTIPLIER,
    COIN_MULTIPLIER, DICE_MULTIPLIER, BLACKJACK_MULTIPLIER, SLOTS_MULTIPLIER
)

class RouletteGame:
    """Американская рулетка"""
    RED = [1, 3, 5, 7, 9, 12, 14, 16, 18, 19, 21, 23, 25, 27, 30, 32, 34, 36]
    BLACK = [2, 4, 6, 8, 10, 11, 13, 15, 17, 20, 22, 24, 26, 28, 29, 31, 33, 35]
    
    @staticmethod
    def spin():
        """Возвращает номер на рулетке (0-36)"""
        return random.randint(0, 36)
    
    @staticmethod
    def check_bet(number: int, bet_type: str):
        """
        Проверяет ставку
        bet_type: red, black, even, odd, number_X (X - число)
        Возвращает (выигрыш, множитель)
        """
        if bet_type == "red":
            return number in RouletteGame.RED
        elif bet_type == "black":
            return number in RouletteGame.BLACK
        elif bet_type == "even":
            return number > 0 and number % 2 == 0
        elif bet_type == "odd":
            return number > 0 and number % 2 == 1
        elif bet_type.startswith("number_"):
            target = int(bet_type.split("_")[1])
            return number == target
        return False
    
    @staticmethod
    def get_multiplier(bet_type: str):
        if bet_type in ["red", "black", "even", "odd"]:
            return ROULETTE_RED_BLACK_MULTIPLIER
        elif bet_type.startswith("number_"):
            return 36  # Прямая ставка - 36:1
        return 1

class CoinGame:
    """Монета (орёл/решка)"""
    
    @staticmethod
    def flip():
        return "heads" if random.random() < 0.5 else "tails"
    
    @staticmethod
    def check_bet(result: str, bet: str):
        return result == bet

class DiceGame:
    """Кости"""
    
    @staticmethod
    def roll():
        return random.randint(1, 6), random.randint(1, 6)
    
    @staticmethod
    def check_bet(dice: tuple, bet_type: str):
        total = dice[0] + dice[1]
        
        if bet_type == "even":
            return total % 2 == 0
        elif bet_type == "odd":
            return total % 2 == 1
        elif bet_type.startswith("over_"):
            threshold = int(bet_type.split("_")[1])
            return total > threshold
        elif bet_type.startswith("under_"):
            threshold = int(bet_type.split("_")[1])
            return total < threshold
        elif bet_type.startswith("equals_"):
            target = int(bet_type.split("_")[1])
            return total == target
        return False

class BlackjackGame:
    """Блэкджек (21)"""
    
    SUITS = ['♠', '♥', '♦', '♣']
    RANKS = ['2', '3', '4', '5', '6', '7', '8', '9', '10', 'J', 'Q', 'K', 'A']
    
    def __init__(self):
        self.deck = self.create_deck()
        self.player_hand = []
        self.dealer_hand = []
        self.shuffle()
    
    @staticmethod
    def create_deck():
        deck = []
        for suit in BlackjackGame.SUITS:
            for rank in BlackjackGame.RANKS:
                deck.append((rank, suit))
        return deck * 4  # 4 колоды
    
    def shuffle(self):
        random.shuffle(self.deck)
    
    def draw_card(self):
        return self.deck.pop()
    
    def get_card_value(self, card):
        rank = card[0]
        if rank in ['J', 'Q', 'K']:
            return 10
        elif rank == 'A':
            return 11
        else:
            return int(rank)
    
    def calculate_hand_value(self, hand):
        total = sum(self.get_card_value(card) for card in hand)
        aces = sum(1 for card in hand if card[0] == 'A')
        
        while total > 21 and aces > 0:
            total -= 10
            aces -= 1
        
        return total
    
    def start_game(self):
        self.player_hand = [self.draw_card(), self.draw_card()]
        self.dealer_hand = [self.draw_card(), self.draw_card()]
        return self.player_hand, self.dealer_hand
    
    def format_card(self, card):
        return f"{card[0]}{card[1]}"

class SlotsGame:
    """Слот-машина"""
    
    SYMBOLS = ['🍎', '🍊', '🍋', '🍇', '⭐']
    
    @staticmethod
    def spin():
        return [random.choice(SlotsGame.SYMBOLS) for _ in range(3)]
    
    @staticmethod
    def check_result(symbols):
        """Проверяет выигрыш"""
        if symbols[0] == symbols[1] == symbols[2]:
            return "jackpot"  # Все три одинаковые - джекпот
        elif symbols[0] == symbols[1] or symbols[1] == symbols[2]:
            return "two_match"  # Две одинаковые
        elif symbols[0] == symbols[2]:
            return "two_match"  # Первая и третья одинаковые
        return "lose"
    
    @staticmethod
    def get_multiplier(result):
        if result == "jackpot":
            return SLOTS_MULTIPLIER * 3  # 15x
        elif result == "two_match":
            return SLOTS_MULTIPLIER // 2  # 2.5x
        return 0
