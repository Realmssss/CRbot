import logging
import asyncio
import random
from datetime import datetime, timedelta
from aiogram import Bot, Dispatcher, types
from aiogram.filters import Command
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.context import FSMContext
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton, CallbackQuery, Message
from aiogram.utils.keyboard import InlineKeyboardBuilder
import json
import os

# Enable logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Bot configuration
BOT_TOKEN = "8766706568:AAHlUlZqYWQq9DvIJYoF0wIb3fu3gHJld74"
ORGANIZER_ID = 123456789  # Replace with actual organizer ID
TESTER_ID = 987654321    # Replace with actual tester ID (angel_zam)

# Initialize bot and dispatcher
bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

# Game data storage
games_data = {}
users_data = {}
locations_data = {
    1: {"name": "Лес", "effect": "Увеличивает шанс критического удара"},
    2: {"name": "Горы", "effect": "Снижает эффективность дальних способностей"},
    3: {"name": "Река", "effect": "Увеличивает скорость восстановления"},
    4: {"name": "Пещера", "effect": "Увеличивает защиту"},
    5: {"name": "Пустыня", "effect": "Уменьшает запас энергии"},
    6: {"name": "Болото", "effect": "Замедляет действия"},
    7: {"name": "Город", "effect": "Нейтральная локация"},
    8: {"name": "Храм", "effect": "Увеличивает силу магических способностей"}
}

# FSM States
class GameStates(StatesGroup):
    waiting_for_players = State()
    choosing_location = State()
    waiting_for_cards_round = State()
    waiting_for_cards_boss = State()
    waiting_for_cards_2v2 = State()
    choosing_card_order = State()
    waiting_for_roll_count = State()
    waiting_for_boss_start_time = State()
    waiting_for_notification_message = State()
    waiting_for_notification_time = State()
    waiting_for_notification_type = State()
    waiting_for_boss_card_number = State()
    waiting_for_2v2_card_number = State()

# Helper functions
def load_user_data():
    """Load user data from file"""
    global users_data
    try:
        if os.path.exists("users_data.json"):
            with open("users_data.json", "r", encoding="utf-8") as f:
                users_data = json.load(f)
    except Exception as e:
        logger.error(f"Error loading user data: {e}")
        users_data = {}

def save_user_data():
    """Save user data to file"""
    try:
        with open("users_data.json", "w", encoding="utf-8") as f:
            json.dump(users_data, f, ensure_ascii=False, indent=4)
    except Exception as e:
        logger.error(f"Error saving user data: {e}")

def get_user_info(user_id):
    """Get user info, create if doesn't exist"""
    if str(user_id) not in users_data:
        users_data[str(user_id)] = {
            "nickname": f"Игрок_{user_id}",
            "cards": [],
            "coins": 0,
            "games_played": 0,
            "daily_fights_left": 7,
            "last_reset_date": str(datetime.now().date()),
            "wins": 0,
            "losses": 0
        }
        save_user_data()
    return users_data[str(user_id)]

def reset_daily_fights():
    """Reset daily fights count for all users"""
    today = str(datetime.now().date())
    
    for user_id, user_info in users_data.items():
        if user_info.get("last_reset_date") != today:
            # Check if it's Saturday to give double fights
            if datetime.now().weekday() == 5:  # Saturday is 5
                user_info["daily_fights_left"] = 14
            else:
                user_info["daily_fights_left"] = 7
            user_info["last_reset_date"] = today
    
    save_user_data()

def get_available_commands(chat_type):
    """Get available commands based on chat type"""
    if chat_type == "private":
        # Private chat commands
        commands = [
            types.BotCommand(command="start", description="Начать работу с ботом"),
            types.BotCommand(command="stats", description="Моя статистика"),
            types.BotCommand(command="set_nickname", description="Установить прозвище"),
            types.BotCommand(command="add_card", description="Добавить карту"),
            types.BotCommand(command="delete_card", description="Удалить карту"),
            types.BotCommand(command="my_cards", description="Мои карты"),
            types.BotCommand(command="locations", description="Доступные локации"),
            types.BotCommand(command="surrender", description="Сдаться"),
            types.BotCommand(command="equal_speed", description="Равная скорость"),
            types.BotCommand(command="test_commands", description="Тестовые команды")
        ]
    elif chat_type == "group" or chat_type == "supergroup":
        # Group chat commands
        commands = [
            types.BotCommand(command="create_game", description="Создать игру"),
            types.BotCommand(command="roll", description="Бросить кубики d4"),
            types.BotCommand(command="locations", description="Доступные локации")
        ]
    else:
        commands = []
    
    return commands

async def set_bot_commands(chat_type, user_id=None):
    """Set bot commands for specific chat type"""
    commands = get_available_commands(chat_type)
    await bot.set_my_commands(commands, scope=types.BotCommandScopeChat(chat_id=user_id) if user_id else None)

# Command handlers
@dp.message(Command("start"))
async def cmd_start(message: Message):
    """Start command handler"""
    user_info = get_user_info(message.from_user.id)
    
    welcome_text = f"""
Привет, {user_info['nickname']}!

Добро пожаловать в игрового бота!

Доступные команды:
/stats - Моя статистика
/set_nickname - Установить прозвище
/add_card - Добавить карту
/delete_card - Удалить карту
/my_cards - Мои карты
/locations - Доступные локации
/surrender - Сдаться
/equal_speed - Равная скорость

Для создания игры используйте /create_game в групповом чате.
Для броска кубиков используйте /roll в групповом чате.
"""
    
    await message.answer(welcome_text)
    await set_bot_commands("private", message.chat.id)

@dp.message(Command("test_commands"))
async def cmd_test_commands(message: Message):
    """Show test commands (only for testers)"""
    if message.from_user.id == TESTER_ID:
        test_commands_text = """
Тестовые команды:
/test_solo - Тест одиночной игры
/test_group - Тест групповой игры
/test_boss - Тест боя с боссом
/test_2v2 - Тест 2 на 2
/test_admin - Админ команды
"""
        await message.answer(test_commands_text)
    else:
        await message.answer("Эта команда доступна только тестировщику.")

@dp.message(Command("stats"))
async def cmd_stats(message: Message):
    """User statistics command"""
    user_info = get_user_info(message.from_user.id)
    
    stats_text = f"""
Статистика игрока {user_info['nickname']}:
- Монеты: {user_info['coins']}
- Игр сыграно: {user_info['games_played']}
- Побед: {user_info['wins']}
- Поражений: {user_info['losses']}
- Осталось боев сегодня: {user_info['daily_fights_left']}
"""
    
    await message.answer(stats_text)

@dp.message(Command("set_nickname"))
async def cmd_set_nickname(message: Message, state: FSMContext):
    """Set nickname command"""
    await message.answer("Введите ваше новое прозвище:")
    await state.set_state(GameStates.waiting_for_players)  # Reusing state temporarily

@dp.message(Command("add_card"))
async def cmd_add_card(message: Message):
    """Add card command"""
    user_info = get_user_info(message.from_user.id)
    
    if len(user_info['cards']) >= 10:  # Maximum 10 cards per user
        await message.answer("Вы достигли максимального количества карт (10). Удалите какую-нибудь.")
        return
    
    await message.answer("Отправьте фото вашей карты:")
    # We'll handle photo in the photo handler

@dp.message(Command("delete_card"))
async def cmd_delete_card(message: Message):
    """Delete card command"""
    user_info = get_user_info(message.from_user.id)
    
    if not user_info['cards']:
        await message.answer("У вас нет карт для удаления.")
        return
    
    keyboard = InlineKeyboardBuilder()
    for i, card in enumerate(user_info['cards']):
        keyboard.add(InlineKeyboardButton(text=f"Карта {i+1}", callback_data=f"delete_card_{i}"))
    
    await message.answer("Выберите карту для удаления:", reply_markup=keyboard.as_markup())

@dp.message(Command("my_cards"))
async def cmd_my_cards(message: Message):
    """Show user's cards"""
    user_info = get_user_info(message.from_user.id)
    
    if not user_info['cards']:
        await message.answer("У вас нет сохраненных карт.")
        return
    
    cards_text = f"Ваши карты ({len(user_info['cards'])}/10):\n"
    for i, card in enumerate(user_info['cards']):
        cards_text += f"{i+1}. {card}\n"
    
    await message.answer(cards_text)

@dp.message(Command("locations"))
async def cmd_locations(message: Message):
    """Show available locations"""
    locations_text = "Доступные локации:\n\n"
    for loc_id, loc_info in locations_data.items():
        locations_text += f"{loc_id}. {loc_info['name']}: {loc_info['effect']}\n"
    
    await message.answer(locations_text)

@dp.message(Command("surrender"))
async def cmd_surrender(message: Message):
    """Surrender command"""
    # This would be handled differently in a real implementation
    # For now just acknowledge the command
    await message.answer("Вы подали запрос на сдачу. Ожидайте решения ведущего.")

@dp.message(Command("equal_speed"))
async def cmd_equal_speed(message: Message):
    """Equal speed command - randomize who goes first"""
    first_player = random.choice(["Игрок 1", "Игрок 2"])
    await message.answer(f"Равная скорость! Первым ходит: {first_player}")

@dp.message(Command("create_game"))
async def cmd_create_game(message: Message, state: FSMContext):
    """Create game command - works in groups"""
    if message.chat.type not in ["group", "supergroup"]:
        await message.answer("Эту команду можно использовать только в групповом чате.")
        return
    
    # Initialize game data
    game_id = str(message.chat.id)
    games_data[game_id] = {
        "chat_id": message.chat.id,
        "host": None,
        "player1": None,
        "player2": None,
        "location": None,
        "round": 1,
        "scores": {"player1": 0, "player2": 0},
        "cards_used": {},
        "current_phase": "waiting_for_players",
        "agreement_status": {
            "player1_agreed": False,
            "player2_agreed": False,
            "host_agreed": False
        },
        "players_confirmed": [],
        "game_type": "pvp"  # pvp, boss, 2v2
    }
    
    keyboard = InlineKeyboardBuilder()
    keyboard.add(InlineKeyboardButton(text="Я буду ведущим", callback_data="set_host"))
    keyboard.add(InlineKeyboardButton(text="Я буду игроком 1", callback_data="set_player1"))
    keyboard.add(InlineKeyboardButton(text="Я буду игроком 2", callback_data="set_player2"))
    keyboard.add(InlineKeyboardButton(text="Отменить игру", callback_data="cancel_game"))
    
    await message.answer("Создана новая игра! Выберите свою роль:", reply_markup=keyboard.as_markup())
    await state.update_data(game_id=game_id)

@dp.message(Command("roll"))
async def cmd_roll(message: Message, state: FSMContext):
    """Roll dice command"""
    if message.chat.type not in ["group", "supergroup"]:
        await message.answer("Эту команду можно использовать только в групповом чате.")
        return
    
    await message.answer("Сколько кубиков d4 бросить? (от 1 до 10)")
    await state.set_state(GameStates.waiting_for_roll_count)

# Photo handler for adding cards
@dp.message(lambda message: message.photo is not None)
async def handle_photo(message: Message):
    """Handle photo messages for adding cards"""
    user_info = get_user_info(message.from_user.id)
    
    # Generate a unique card identifier
    card_id = f"card_{len(user_info['cards']) + 1}_{message.date.timestamp()}"
    user_info['cards'].append(card_id)
    save_user_data()
    
    await message.answer(f"Карта добавлена! Теперь у вас {len(user_info['cards'])} карт(ы).")

# Callback query handlers
@dp.callback_query(lambda c: c.data.startswith('set_'))
async def process_role_selection(callback_query: CallbackQuery, state: FSMContext):
    """Process role selection"""
    game_id = str(callback_query.message.chat.id)
    
    if game_id not in games_data:
        await callback_query.answer("Игра уже завершена или не существует.")
        return
    
    game_data = games_data[game_id]
    
    user_id = callback_query.from_user.id
    user_info = get_user_info(user_id)
    
    if callback_query.data == "set_host":
        if game_data["host"] is not None:
            await callback_query.answer("Ведущий уже назначен!", show_alert=True)
            return
        game_data["host"] = user_id
        game_data["agreement_status"]["host_agreed"] = True
        game_data["players_confirmed"].append(user_id)
        
    elif callback_query.data == "set_player1":
        if game_data["player1"] is not None:
            await callback_query.answer("Игрок 1 уже назначен!", show_alert=True)
            return
        if user_id == game_data["host"]:
            await callback_query.answer("Ведущий не может быть игроком 1!", show_alert=True)
            return
        game_data["player1"] = user_id
        game_data["agreement_status"]["player1_agreed"] = True
        game_data["players_confirmed"].append(user_id)
        
    elif callback_query.data == "set_player2":
        if game_data["player2"] is not None:
            await callback_query.answer("Игрок 2 уже назначен!", show_alert=True)
            return
        if user_id == game_data["host"] or user_id == game_data["player1"]:
            await callback_query.answer("Вы уже заняли другую роль!", show_alert=True)
            return
        game_data["player2"] = user_id
        game_data["agreement_status"]["player2_agreed"] = True
        game_data["players_confirmed"].append(user_id)
    
    # Check if all participants agreed
    if (game_data["agreement_status"]["host_agreed"] and 
        game_data["agreement_status"]["player1_agreed"] and 
        game_data["agreement_status"]["player2_agreed"]):
        
        # Show selected roles
        host_nick = get_user_info(game_data["host"])["nickname"]
        player1_nick = get_user_info(game_data["player1"])["nickname"] if game_data["player1"] else "Не выбран"
        player2_nick = get_user_info(game_data["player2"])["nickname"] if game_data["player2"] else "Не выбран"
        
        roles_text = f"""
Состав игры подтвержден!
- Ведущий: {host_nick}
- Игрок 1: {player1_nick}
- Игрок 2: {player2_nick}

Выберите локацию:
"""
        
        keyboard = InlineKeyboardBuilder()
        for loc_id, loc_info in locations_data.items():
            keyboard.add(InlineKeyboardButton(
                text=loc_info["name"], 
                callback_data=f"select_location_{loc_id}"
            ))
        
        keyboard.add(InlineKeyboardButton(text="Без локации", callback_data="no_location"))
        
        await callback_query.message.edit_text(roles_text, reply_markup=keyboard.as_markup())
        game_data["current_phase"] = "choosing_location"
    else:
        # Update the message with current status
        status_text = f"""
Текущий статус:
- Ведущий: {'✓' if game_data['agreement_status']['host_agreed'] else '✗'}
- Игрок 1: {'✓' if game_data['agreement_status']['player1_agreed'] else '✗'}
- Игрок 2: {'✓' if game_data['agreement_status']['player2_agreed'] else '✗'}

Ожидание согласия всех участников...
"""
        await callback_query.message.edit_text(status_text)
    
    await callback_query.answer()

@dp.callback_query(lambda c: c.data.startswith('select_location_') or c.data == 'no_location')
async def process_location_selection(callback_query: CallbackQuery, state: FSMContext):
    """Process location selection"""
    game_id = str(callback_query.message.chat.id)
    
    if game_id not in games_data:
        await callback_query.answer("Игра уже завершена или не существует.")
        return
    
    game_data = games_data[game_id]
    
    if callback_query.data == 'no_location':
        game_data["location"] = None
        location_name = "Без локации"
        location_effect = "Нет специальных эффектов"
    else:
        loc_id = int(callback_query.data.split('_')[2])
        game_data["location"] = loc_id
        location_name = locations_data[loc_id]["name"]
        location_effect = locations_data[loc_id]["effect"]
    
    # Show location info
    if game_data["location"]:
        location_info = f"Выбрана локация: {location_name}\nЭффект: {location_effect}"
    else:
        location_info = "Выбрана локация: Без локации"
    
    await callback_query.message.edit_text(location_info)
    
    # Start the game
    player1_nick = get_user_info(game_data["player1"])["nickname"]
    player2_nick = get_user_info(game_data["player2"])["nickname"]
    
    game_start_msg = f"""
Игра начинается!
Локация: {location_name if game_data['location'] else 'Без локации'}

Счет: {player1_nick} 0 : 0 {player2_nick}

Игроки, пришлите ваши карты и номер способности (от 0 до 3):
"""
    
    await callback_query.message.answer(game_start_msg)
    game_data["current_phase"] = "waiting_for_cards_round"
    
    # Notify players to send their cards
    await bot.send_message(game_data["player1"], 
                          f"Пришлите фото своей карты и номер способности (от 0 до 3)")
    await bot.send_message(game_data["player2"], 
                          f"Пришлите фото своей карты и номер способности (от 0 до 3)")
    
    await callback_query.answer()

@dp.callback_query(lambda c: c.data.startswith('delete_card_'))
async def process_card_deletion(callback_query: CallbackQuery):
    """Process card deletion"""
    card_index = int(callback_query.data.split('_')[2])
    user_info = get_user_info(callback_query.from_user.id)
    
    if card_index < len(user_info['cards']):
        deleted_card = user_info['cards'][card_index]
        del user_info['cards'][card_index]
        save_user_data()
        
        # Notify in group chat if in a game
        for game_id, game_data in games_data.items():
            if (callback_query.from_user.id in [game_data.get("player1"), 
                                              game_data.get("player2"), 
                                              game_data.get("host")]):
                player_nick = user_info["nickname"]
                await bot.send_message(
                    game_data["chat_id"], 
                    f"Игрок {player_nick} удалил карту: {deleted_card}"
                )
                break
        
        await callback_query.message.edit_text("Карта удалена!")
    else:
        await callback_query.answer("Ошибка: карта не найдена.", show_alert=True)
    
    await callback_query.answer()

@dp.callback_query(lambda c: c.data == 'cancel_game')
async def cancel_game(callback_query: CallbackQuery):
    """Cancel game"""
    game_id = str(callback_query.message.chat.id)
    
    if game_id in games_data:
        del games_data[game_id]
    
    await callback_query.message.edit_text("Игра отменена.")
    await callback_query.answer()

# Handle ability number input
@dp.message(lambda message: message.text and message.text.isdigit() and 0 <= int(message.text) <= 3)
async def handle_ability_number(message: Message):
    """Handle ability number input"""
    # This would be expanded in a full implementation
    ability_num = int(message.text)
    await message.answer(f"Номер способности {ability_num} принят.")

# Roll dice handler
@dp.message(GameStates.waiting_for_roll_count)
async def handle_roll_count(message: Message, state: FSMContext):
    """Handle roll count input"""
    try:
        count = int(message.text)
        if 1 <= count <= 10:
            # Roll the dice
            rolls = [random.randint(1, 4) for _ in range(count)]
            result_text = f"Брошено {count} кубиков d4: {rolls}\n"
            
            # Check if any die shows 4 (success condition)
            if 4 in rolls:
                success_count = rolls.count(4)
                result_text += f"УСПЕХ! Выпало {success_count} четверок."
            else:
                result_text += "НЕУДАЧА! Ни одной четверки."
            
            await message.answer(result_text)
            await state.clear()
        else:
            await message.answer("Введите число от 1 до 10.")
    except ValueError:
        await message.answer("Введите корректное число.")

# Nickname setting handler
@dp.message(GameStates.waiting_for_players)
async def handle_nickname_setting(message: Message, state: FSMContext):
    """Handle nickname setting"""
    user_info = get_user_info(message.from_user.id)
    user_info["nickname"] = message.text
    save_user_data()
    
    await message.answer(f"Ваше прозвище установлено: {message.text}")
    await state.clear()

# Boss battle reminder scheduler (simplified)
async def boss_battle_reminder():
    """Send boss battle reminders"""
    while True:
        now = datetime.now()
        
        # Check if it's Sunday at 12:00
        if now.weekday() == 6 and now.hour == 12 and now.minute == 0:
            # Sunday boss battle announcement
            for user_id in users_data.keys():
                try:
                    await bot.send_message(int(user_id), "⚔️ Битва с боссом начнётся в 12:00! Голосование за участие...")
                    
                    # Create poll for participation
                    keyboard = InlineKeyboardBuilder()
                    keyboard.add(InlineKeyboardButton(text="Участвовать", callback_data="boss_join"))
                    keyboard.add(InlineKeyboardButton(text="Не участвовать", callback_data="boss_decline"))
                    
                    await bot.send_message(int(user_id), "Будете участвовать в битве с боссом?", reply_markup=keyboard.as_markup())
                except Exception as e:
                    logger.error(f"Error sending boss battle reminder to {user_id}: {e}")
        
        # Check if it's Friday at 8:00 AM for organizer info
        if now.weekday() == 4 and now.hour == 8 and now.minute == 0:
            try:
                await bot.send_message(ORGANIZER_ID, "Введите дополнительную информацию для битвы с боссом и время начала:")
            except Exception as e:
                logger.error(f"Error sending organizer info request: {e}")
        
        await asyncio.sleep(60)  # Check every minute

# Daily reset scheduler
async def daily_reset_scheduler():
    """Reset daily fight counters"""
    while True:
        now = datetime.now()
        
        # Reset at midnight
        if now.hour == 0 and now.minute == 0:
            reset_daily_fights()
        
        await asyncio.sleep(60)  # Check every minute

# Main function to run the bot
async def main():
    """Main function to run the bot"""
    # Load existing user data
    load_user_data()
    
    # Set up schedulers as background tasks
    scheduler_task1 = asyncio.create_task(boss_battle_reminder())
    scheduler_task2 = asyncio.create_task(daily_reset_scheduler())
    
    # Start polling
    try:
        await dp.start_polling(bot)
    finally:
        scheduler_task1.cancel()
        scheduler_task2.cancel()

if __name__ == "__main__":
    asyncio.run(main())