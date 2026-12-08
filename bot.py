import asyncio
import random
import os
from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command, CommandStart
from aiogram.types import (
    Message, CallbackQuery,
    InlineKeyboardMarkup, InlineKeyboardButton,
)

TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")

bot = Bot(token=TOKEN)
dp = Dispatcher()

# ---------- КОНТЕНТ ----------
FACTS = [
    "🐙 У осьминога три сердца и голубая кровь.",
    "🍯 Мёд не портится — археологи находили съедобный мёд возрастом 3000 лет.",
    "🌙 На Луне есть запах пороха — так описывают астронавты.",
    "🐌 Улитки могут спать до 3 лет подряд.",
    "🍌 Бананы — это ягоды, а малина — нет.",
]

JOKES = [
    "— Как называется боязнь прийти на работу вовремя?\n— Прокрастинация 😅",
    "— Что сказал программист своему коту?\n— Не трогай мышку, это не та 🐭",
    "— Почему скелет не пошёл на вечеринку?\n— У него не было тела для танцев 💀",
]

COMPLIMENTS = [
    "✨ У тебя отличное чувство юмора — это доказано случайностью моих шуток!",
    "🌟 Ты выглядишь как человек, который сегодня что-то сделает великое.",
]

PREDICTIONS = [
    "🔮 Сегодня тебя ждёт приятная неожиданность... скорее всего, в виде кофе.",
    "🔮 На этой неделе тебе улыбнётся удача. Улыбнись в ответ!",
]

QUOTES = [
    "«Единственный способ сделать выдающуюся работу — любить то, что ты делаешь». — Стив Джобс",
    "«Не бойтесь отказываться от хорошего ради великого». — Джон Рокфеллер",
    "«Если ты не можешь объяснить это просто, значит, ты сам этого не понимаешь». — Ричард Фейнман",
    "«Чтобы дойти до цели, надо прежде всего идти». — Оноре де Бальзак",
]

WHO_ARE_YOU = [
    "🐱 Сонный кот, который хочет только спать и есть",
    "👑 Повелитель печенек и сладостей",
    "💻 Хакер, который забыл пароль от своего Wi-Fi",
    "🚀 Космический путешественник, застрявший на Земле",
    "🦸‍♂️ Тайный супергерой, скрывающий свои силы от коллег",
    "🧘‍♂️ Мастер дзена, который уже 10 минут смотрит в одну точку",
]

# ---------- КЛАВИАТУРЫ ----------
def menu() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🎲 Факт", callback_data="fact"),
         InlineKeyboardButton(text="😄 Шутка", callback_data="joke")],
        [InlineKeyboardButton(text="💐 Комплимент", callback_data="compliment"),
         InlineKeyboardButton(text="🔮 Предсказание", callback_data="prediction")],
        [InlineKeyboardButton(text="📜 Цитата дня", callback_data="quote"),
         InlineKeyboardButton(text="🎭 Кто ты сегодня?", callback_data="who_am_i")],
        [InlineKeyboardButton(text="🎲 Кубик", callback_data="dice"),
         InlineKeyboardButton(text="🪙 Монетка", callback_data="coin")],
        [InlineKeyboardButton(text="✊✌️✋ Камень-Ножницы-Бумага", callback_data="rps_start")],
        [InlineKeyboardButton(text="❌⭕ Крестики-нолики", callback_data="ttt_start")],
        [InlineKeyboardButton(text="⚔️ Дуэль с ботом", callback_data="duel")],
    ])

def duel_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="⚔️ Атаковать", callback_data="duel_attack")],
        [InlineKeyboardButton(text="🏳️ Сдаться", callback_data="duel_surrender")],
    ])

def rps_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="✊ Камень", callback_data="rps_rock"),
         InlineKeyboardButton(text="✌️ Ножницы", callback_data="rps_scissors"),
         InlineKeyboardButton(text="✋ Бумага", callback_data="rps_paper")]
    ])

duels = {}

# ---------- ЛОГИКА КРЕСТИКОВ-НОЛИКОВ ----------
def ttt_get_kb(board: list) -> InlineKeyboardMarkup:
    """Создает клавиатуру 3x3 на основе текущего состояния доски"""
    kb = []
    for i in range(0, 9, 3):
        row = []
        for j in range(3):
            idx = i + j
            text = board[idx] if board[idx] != " " else "⬜"
            # Если клетка занята, вешаем заглушку, чтобы нельзя было нажать
            cb = f"ttt_move_{idx}" if board[idx] == " " else "ttt_ignore"
            row.append(InlineKeyboardButton(text=text, callback_data=cb))
        kb.append(row)
    
    # Кнопка выхода в меню
    kb.append([InlineKeyboardButton(text="🔙 В меню", callback_data="back_to_menu")])
    return InlineKeyboardMarkup(inline_keyboard=kb)

def ttt_check_win(board: list) -> str:
    """Проверяет, есть ли победитель. Возвращает 'X', 'O', 'Draw' или None"""
    win_lines = [
        [0, 1, 2], [3, 4, 5], [6, 7, 8], # Горизонтали
        [0, 3, 6], [1, 4, 7], [2, 5, 8], # Вертикали
        [0, 4, 8], [2, 4, 6]             # Диагонали
    ]
    for line in win_lines:
        if board[line[0]] == board[line[1]] == board[line[2]] != " ":
            return board[line[0]]
    if " " not in board:
        return "Draw"
    return None

def ttt_bot_move(board: list):
    """Умный ход бота (О)"""
    # 1. Проверяем, может ли бот выиграть следующим ходом
    for i in range(9):
        if board[i] == " ":
            board[i] = "O"
            if ttt_check_win(board) == "O":
                return
            board[i] = " "
            
    # 2. Проверяем, нужно ли блокировать игрока (X)
    for i in range(9):
        if board[i] == " ":
            board[i] = "X"
            if ttt_check_win(board) == "X":
                board[i] = "O" # Блокируем!
                return
            board[i] = " "
            
    # 3. Если центр свободен, занимаем его
    if board[4] == " ":
        board[4] = "O"
        return
        
    # 4. Занимаем любой свободный угол
    corners = [0, 2, 6, 8]
    free_corners = [c for c in corners if board[c] == " "]
    if free_corners:
        board[random.choice(free_corners)] = "O"
        return
        
    # 5. Иначе занимаем любую свободную клетку
    free_cells = [i for i, cell in enumerate(board) if cell == " "]
    if free_cells:
        board[random.choice(free_cells)] = "O"

# ---------- ХЕНДЛЕРЫ БАЗОВЫЕ ----------
@dp.message(CommandStart())
async def start(message: Message):
    await message.answer(
        f"Привет, {message.from_user.first_name}! 👋\n\n"
        "Я — <b>Позитив-бот</b>. Выбирай кнопку!",
        parse_mode="HTML",
        reply_markup=menu(),
    )

@dp.message(Command("fact"))
async def fact_cmd(message: Message):
    await message.answer("🎲 " + random.choice(FACTS))

@dp.message(Command("joke"))
async def joke_cmd(message: Message):
    await message.answer("😄 " + random.choice(JOKES))

# ---------- ОБРАБОТКА КНОПОК МЕНЮ ----------
@dp.callback_query(F.data.in_({"fact", "joke", "compliment", "prediction", "quote", "who_am_i"}))
async def cb_content(call: CallbackQuery):
    mapping = {
        "fact": ("🎲 ", FACTS),
        "joke": ("😄 ", JOKES),
        "compliment": ("💐 ", COMPLIMENTS),
        "prediction": ("", PREDICTIONS),
        "quote": ("📜 ", QUOTES),
        "who_am_i": ("🎭 <b>Сегодня ты:</b>\n", WHO_ARE_YOU),
    }
    prefix, pool = mapping[call.data]
    await call.message.answer(prefix + random.choice(pool), parse_mode="HTML")
    await call.answer()

@dp.callback_query(F.data == "dice")
async def cb_dice(call: CallbackQuery):
    await call.message.answer_dice(emoji="🎲")
    await call.answer()

@dp.callback_query(F.data == "coin")
async def cb_coin(call: CallbackQuery):
    await call.message.answer(f"🪙 {random.choice(['Орёл 🦅', 'Решка 🪙'])}!")
    await call.answer()

# ---------- ИГРА: КАМЕНЬ-НОЖНИЦЫ-БУМАГА ----------
@dp.callback_query(F.data == "rps_start")
async def cb_rps_start(call: CallbackQuery):
    await call.message.answer("Выбирай свой ход! 👇", reply_markup=rps_kb())
    await call.answer()

@dp.callback_query(F.data.startswith("rps_"))
async def cb_rps_play(call: CallbackQuery):
    if call.data == "rps_start":
        return
    user_choice = call.data.split("_")[1]
    bot_choice = random.choice(["rock", "scissors", "paper"])
    choices_map = {"rock": "✊ Камень", "scissors": "✌️ Ножницы", "paper": "✋ Бумага"}
    
    if user_choice == bot_choice:
        result = "🤝 <b>Ничья!</b>"
    elif (user_choice == "rock" and bot_choice == "scissors") or \
         (user_choice == "scissors" and bot_choice == "paper") or \
         (user_choice == "paper" and bot_choice == "rock"):
        result = "🏆 <b>Ты победил!</b>"
    else:
        result = "💀 <b>Бот победил!</b>"
        
    await call.message.edit_text(
        f"Ты выбрал: {choices_map[user_choice]}\n"
        f"Бот выбрал: {choices_map[bot_choice]}\n\n"
        f"{result}",
        parse_mode="HTML",
        reply_markup=menu()
    )
    await call.answer()

# ---------- ИГРА: КРЕСТИКИ-НОЛИКИ ----------
# Храним доски в памяти: {user_id: [список из 9 клеток]}
ttt_games = {}

@dp.callback_query(F.data == "ttt_start")
async def cb_ttt_start(call: CallbackQuery):
    uid = call.from_user.id
    ttt_games[uid] = [" "] * 9  # Чистая доска
    await call.message.edit_text(
        "❌⭕ <b>Крестики-нолики</b>\n\nТы играешь за ❌. Сделай свой ход!",
        parse_mode="HTML",
        reply_markup=ttt_get_kb(ttt_games[uid])
    )
    await call.answer()

@dp.callback_query(F.data.startswith("ttt_move_"))
async def cb_ttt_move(call: CallbackQuery):
    uid = call.from_user.id
    if uid not in ttt_games:
        await call.answer("Игра устарела. Начни заново из меню!", show_alert=True)
        return
        
    board = ttt_games[uid]
    idx = int(call.data.split("_")[-1])
    
    if board[idx] != " ":
        await call.answer("Эта клетка уже занята!")
        return
        
    # Ход игрока
    board[idx] = "❌"
    
    # Проверяем победу игрока
    res = ttt_check_win(board)
    if res == "❌":
        await call.message.edit_text("🎉 <b>Ты победил! Отличная игра.</b>", parse_mode="HTML", reply_markup=menu())
        del ttt_games[uid]
        await call.answer()
        return
    elif res == "Draw":
        await call.message.edit_text("🤝 <b>Ничья! Это была равная битва.</b>", parse_mode="HTML", reply_markup=menu())
        del ttt_games[uid]
        await call.answer()
        return

    # Ход бота
    ttt_bot_move(board)
    
    # Проверяем победу бота или ничью
    res = ttt_check_win(board)
    if res == "O":
        await call.message.edit_text("💀 <b>Бот победил! Не расстраивайся.</b>", parse_mode="HTML", reply_markup=menu())
        del ttt_games[uid]
        await call.answer()
        return
    elif res == "Draw":
        await call.message.edit_text("🤝 <b>Ничья!</b>", parse_mode="HTML", reply_markup=menu())
        del ttt_games[uid]
        await call.answer()
        return

    # Обновляем поле
    await call.message.edit_reply_markup(reply_markup=ttt_get_kb(board))
    await call.answer()

@dp.callback_query(F.data == "ttt_ignore")
async def cb_ttt_ignore(call: CallbackQuery):
    await call.answer("Клетка занята!")

# ---------- КНОПКА "В МЕНЮ" ----------
@dp.callback_query(F.data == "back_to_menu")
async def cb_back_menu(call: CallbackQuery):
    ttt_games.pop(call.from_user.id, None) # Чистим игру
    await call.message.edit_text("Главное меню 👇", reply_markup=menu())
    await call.answer()

# ---------- ДУЭЛЬ ----------
@dp.callback_query(F.data == "duel")
async def cb_duel(call: CallbackQuery):
    uid = call.from_user.id
    duels[uid] = {"player_hp": 3, "bot_hp": 3}
    await call.message.answer(
        "⚔️ <b>Дуэль началась!</b>\n\n❤️ Ты: 3\n🤖 Бот: 3",
        parse_mode="HTML",
        reply_markup=duel_kb(),
    )
    await call.answer()

@dp.callback_query(F.data == "duel_attack")
async def cb_attack(call: CallbackQuery):
    uid = call.from_user.id
    d = duels.get(uid)
    if not d:
        await call.answer("Сначала начни дуэль из меню!", show_alert=True)
        return

    p_dmg = random.randint(0, 1)
    d["bot_hp"] = max(0, d["bot_hp"] - p_dmg)

    if d["bot_hp"] == 0:
        await call.message.edit_text(
            f"⚔️ Ты бьёшь на <b>{p_dmg}</b> урона!\n\n🏆 <b>ПОБЕДА!</b>",
            parse_mode="HTML", reply_markup=menu(),
        )
        del duels[uid]
        await call.answer()
        return

    b_dmg = random.randint(0, 1)
    d["player_hp"] = max(0, d["player_hp"] - b_dmg)

    if d["player_hp"] == 0:
        await call.message.edit_text(
            f"⚔️ Ты бьёшь на {p_dmg}\n🤖 Бот бьёт на {b_dmg}\n\n💀 <b>Ты проиграл...</b>",
            parse_mode="HTML", reply_markup=menu(),
        )
        del duels[uid]
        await call.answer()
        return

    await call.message.edit_text(
        f"⚔️ Ты бьёшь на {p_dmg}\n🤖 Бот бьёт на {b_dmg}\n\n"
        f"❤️ Ты: {d['player_hp']}\n🤖 Бот: {d['bot_hp']}",
        parse_mode="HTML", reply_markup=duel_kb(),
    )
    await call.answer()

@dp.callback_query(F.data == "duel_surrender")
async def cb_surrender(call: CallbackQuery):
    duels.pop(call.from_user.id, None)
    await call.message.edit_text("🏳️ Ты сдался. Бот хихикает.", reply_markup=menu())
    await call.answer()

# ---------- ФОЛЛБЭК ----------
@dp.message()
async def fallback(message: Message):
    await message.answer("Не понял 🤔 Вот меню!", reply_markup=menu())

async def main():
    print("Бот запущен 🚀")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
