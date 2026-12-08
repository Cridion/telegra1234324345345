import asyncio
import random
import os
from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command, CommandStart
from aiogram.types import (
    Message, CallbackQuery,
    InlineKeyboardMarkup, InlineKeyboardButton,
)
from openai import AsyncOpenAI

# --- ИНИЦИАЛИЗАЦИЯ ---
TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY")

bot = Bot(token=TOKEN)
dp = Dispatcher()

# Клиент для DeepSeek (использует библиотеку OpenAI)
ai_client = AsyncOpenAI(
    api_key=DEEPSEEK_API_KEY,
    base_url="https://api.deepseek.com"
)

# Хранилище памяти: {user_id: [ {"role": "...", "content": "..."}, ... ]}
chat_histories = {}

# Системный промпт (характер бота)
SYSTEM_PROMPT = {
    "role": "system",
    "content":"Ты — как доктор Кокс из сериала Клиника но ИИ-помощник в Telegram. Отвечай кратко, с характерным юмором и эмодзи."  # "Ты — веселый и дружелюбный ИИ-помощник в Telegram. Отвечай кратко, с юмором и эмодзи."
}

# ---------- КОНТЕНТ ДЛЯ КНОПОК ----------
FACTS = [
    "🐙 У осьминога три сердца и голубая кровь.",
    "🍯 Мёд не портится — археологи находили съедобный мёд возрастом 3000 лет.",
    "🌙 На Луне есть запах пороха — так описывают астронавты.",
]

JOKES = [
    "— Как называется боязнь прийти на работу вовремя?\n— Прокрастинация 😅",
    "— Что сказал программист своему коту?\n— Не трогай мышку, это не та 🐭",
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
    "«Чтобы дойти до цели, надо прежде всего идти». — Оноре де Бальзак",
]

WHO_ARE_YOU = [
    "🐱 Сонный кот, который хочет только спать и есть",
    "💻 Хакер, который забыл пароль от своего Wi-Fi",
    "🚀 Космический путешественник, застрявший на Земле",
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

# (Функции duel_kb, rps_kb и логика крестиков-ноликов остаются без изменений)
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

def ttt_get_kb(board: list) -> InlineKeyboardMarkup:
    kb = []
    for i in range(0, 9, 3):
        row = []
        for j in range(3):
            idx = i + j
            text = board[idx] if board[idx] != " " else "⬜"
            cb = f"ttt_move_{idx}" if board[idx] == " " else "ttt_ignore"
            row.append(InlineKeyboardButton(text=text, callback_data=cb))
        kb.append(row)
    kb.append([InlineKeyboardButton(text="🔙 В меню", callback_data="back_to_menu")])
    return InlineKeyboardMarkup(inline_keyboard=kb)

def ttt_check_win(board: list) -> str:
    win_lines = [[0,1,2],[3,4,5],[6,7,8],[0,3,6],[1,4,7],[2,5,8],[0,4,8],[2,4,6]]
    for line in win_lines:
        if board[line[0]] == board[line[1]] == board[line[2]] != " ":
            return board[line[0]]
    if " " not in board: return "Draw"
    return None

def ttt_bot_move(board: list):
    for i in range(9):
        if board[i] == " ":
            board[i] = "O"
            if ttt_check_win(board) == "O": return
            board[i] = " "
    for i in range(9):
        if board[i] == " ":
            board[i] = "X"
            if ttt_check_win(board) == "X":
                board[i] = "O"
                return
            board[i] = " "
    if board[4] == " ": board[4] = "O"; return
    corners = [0, 2, 6, 8]
    free_corners = [c for c in corners if board[c] == " "]
    if free_corners:
        board[random.choice(free_corners)] = "O"
        return
    free_cells = [i for i, cell in enumerate(board) if cell == " "]
    if free_cells: board[random.choice(free_cells)] = "O"

duels = {}
ttt_games = {}

# ---------- ФУНКЦИЯ ОБЩЕНИЯ С ИИ ----------
async def get_ai_response(user_id: int, text: str) -> str:
    # Если пользователь пишет впервые, создаем ему историю с системным промптом
    if user_id not in chat_histories:
        chat_histories[user_id] = [SYSTEM_PROMPT]
    
    # Добавляем новое сообщение пользователя
    chat_histories[user_id].append({"role": "user", "content": text})
    
    # Ограничиваем память: оставляем системный промпт + последние 10 сообщений
    if len(chat_histories[user_id]) > 11:
        chat_histories[user_id] = [chat_histories[user_id][0]] + chat_histories[user_id][-10:]
    
    try:
        # Запрос к DeepSeek
        response = await ai_client.chat.completions.create(
            model="deepseek-chat",
            messages=chat_histories[user_id],
            max_tokens=500 # Ограничиваем длину ответа
        )
        bot_reply = response.choices[0].message.content
        
        # Сохраняем ответ бота в историю
        chat_histories[user_id].append({"role": "assistant", "content": bot_reply})
        
        return bot_reply
    except Exception as e:
        print(f"Ошибка ИИ: {e}")
        return "Упс, мои нейроны перегрелись 🤖 Попробуйте еще раз чуть позже."

# ---------- ХЕНДЛЕРЫ БАЗОВЫЕ ----------
@dp.message(CommandStart())
async def start(message: Message):
    # Очищаем память при команде /start
    chat_histories.pop(message.from_user.id, None)
    await message.answer(
        f"Привет, {message.from_user.first_name}! 👋\n\n"
        "Я — твой умный ИИ-бот. Ты можешь нажимать кнопки в меню или просто написать мне любой вопрос, "
        "и я отвечу благодаря технологиям DeepSeek!\n\n"
        "Чтобы я забыл наш разговор, напиши /reset.",
        parse_mode="HTML",
        reply_markup=menu(),
    )

@dp.message(Command("reset"))
async def reset_memory(message: Message):
    chat_histories.pop(message.from_user.id, None)
    await message.answer("🧠 Память очищена! Давай начнем общаться с чистого листа.", reply_markup=menu())

# ---------- ОБРАБОТЧИК ИИ (Ловит весь текст, кроме команд) ----------
@dp.message(F.text & ~F.text.startswith("/"))
async def ai_chat(message: Message):
    # Показываем статус "печатает..."
    await bot.send_chat_action(chat_id=message.chat.id, action="typing")
    
    # Получаем ответ от ИИ
    reply = await get_ai_response(message.from_user.id, message.text)
    
    # Отправляем
    await message.answer(reply, reply_markup=menu())

# ---------- ОБРАБОТКА КНОПОК (ФАКТЫ, ШУТКИ И Т.Д.) ----------
@dp.callback_query(F.data.in_({"fact", "joke", "compliment", "prediction", "quote", "who_am_i"}))
async def cb_content(call: CallbackQuery):
    mapping = {
        "fact": ("🎲 ", FACTS), "joke": ("😄 ", JOKES), "compliment": ("💐 ", COMPLIMENTS),
        "prediction": ("", PREDICTIONS), "quote": ("📜 ", QUOTES), "who_am_i": ("🎭 <b>Сегодня ты:</b>\n", WHO_ARE_YOU),
    }
    prefix, pool = mapping[call.data]
    await call.message.answer(prefix + random.choice(pool), parse_mode="HTML")
    await call.answer()

# ---------- ИГРЫ (Кубик, Монетка, RPS, Крестики, Дуэль) ----------
@dp.callback_query(F.data == "dice")
async def cb_dice(call: CallbackQuery):
    await call.message.answer_dice(emoji="🎲")
    await call.answer()

@dp.callback_query(F.data == "coin")
async def cb_coin(call: CallbackQuery):
    await call.message.answer(f"🪙 {random.choice(['Орёл 🦅', 'Решка 🪙'])}!")
    await call.answer()

@dp.callback_query(F.data == "rps_start")
async def cb_rps_start(call: CallbackQuery):
    await call.message.answer("Выбирай свой ход! 👇", reply_markup=rps_kb())
    await call.answer()

@dp.callback_query(F.data.startswith("rps_"))
async def cb_rps_play(call: CallbackQuery):
    if call.data == "rps_start": return
    user_choice = call.data.split("_")[1]
    bot_choice = random.choice(["rock", "scissors", "paper"])
    choices_map = {"rock": "✊ Камень", "scissors": "✌️ Ножницы", "paper": "✋ Бумага"}
    if user_choice == bot_choice: result = "🤝 <b>Ничья!</b>"
    elif (user_choice == "rock" and bot_choice == "scissors") or \
         (user_choice == "scissors" and bot_choice == "paper") or \
         (user_choice == "paper" and bot_choice == "rock"): result = "🏆 <b>Ты победил!</b>"
    else: result = "💀 <b>Бот победил!</b>"
    await call.message.edit_text(f"Ты: {choices_map[user_choice]}\nБот: {choices_map[bot_choice]}\n\n{result}", parse_mode="HTML", reply_markup=menu())
    await call.answer()

@dp.callback_query(F.data == "ttt_start")
async def cb_ttt_start(call: CallbackQuery):
    ttt_games[call.from_user.id] = [" "] * 9
    await call.message.edit_text("❌⭕ <b>Ты играешь за ❌. Твой ход!</b>", parse_mode="HTML", reply_markup=ttt_get_kb(ttt_games[call.from_user.id]))
    await call.answer()

@dp.callback_query(F.data.startswith("ttt_move_"))
async def cb_ttt_move(call: CallbackQuery):
    uid = call.from_user.id
    if uid not in ttt_games: await call.answer("Игра устарела.", show_alert=True); return
    board = ttt_games[uid]
    idx = int(call.data.split("_")[-1])
    if board[idx] != " ": await call.answer("Занято!"); return
    board[idx] = "❌"
    
    res = ttt_check_win(board)
    if res == "❌":
        await call.message.edit_text("🎉 <b>Ты победил!</b>", parse_mode="HTML", reply_markup=menu()); del ttt_games[uid]; await call.answer(); return
    elif res == "Draw":
        await call.message.edit_text("🤝 <b>Ничья!</b>", parse_mode="HTML", reply_markup=menu()); del ttt_games[uid]; await call.answer(); return

    ttt_bot_move(board)
    res = ttt_check_win(board)
    if res == "O":
        await call.message.edit_text("💀 <b>Бот победил!</b>", parse_mode="HTML", reply_markup=menu()); del ttt_games[uid]; await call.answer(); return
    elif res == "Draw":
        await call.message.edit_text("🤝 <b>Ничья!</b>", parse_mode="HTML", reply_markup=menu()); del ttt_games[uid]; await call.answer(); return

    await call.message.edit_reply_markup(reply_markup=ttt_get_kb(board))
    await call.answer()

@dp.callback_query(F.data == "ttt_ignore")
async def cb_ttt_ignore(call: CallbackQuery):
    await call.answer("Занято!")

@dp.callback_query(F.data == "back_to_menu")
async def cb_back_menu(call: CallbackQuery):
    ttt_games.pop(call.from_user.id, None)
    await call.message.edit_text("Главное меню 👇", reply_markup=menu())
    await call.answer()

@dp.callback_query(F.data == "duel")
async def cb_duel(call: CallbackQuery):
    duels[call.from_user.id] = {"player_hp": 3, "bot_hp": 3}
    await call.message.answer("⚔️ <b>Дуэль началась!</b>\n\n❤️ Ты: 3\n🤖 Бот: 3", parse_mode="HTML", reply_markup=duel_kb())
    await call.answer()

@dp.callback_query(F.data == "duel_attack")
async def cb_attack(call: CallbackQuery):
    uid = call.from_user.id
    d = duels.get(uid)
    if not d: await call.answer("Начни дуэль из меню!", show_alert=True); return
    p_dmg = random.randint(0, 1)
    d["bot_hp"] = max(0, d["bot_hp"] - p_dmg)
    if d["bot_hp"] == 0:
        await call.message.edit_text(f"⚔️ Урон: {p_dmg}\n\n🏆 <b>ПОБЕДА!</b>", parse_mode="HTML", reply_markup=menu()); del duels[uid]; await call.answer(); return
    b_dmg = random.randint(0, 1)
    d["player_hp"] = max(0, d["player_hp"] - b_dmg)
    if d["player_hp"] == 0:
        await call.message.edit_text(f"⚔️ Урон: {p_dmg}\n🤖 Урон: {b_dmg}\n\n💀 <b>Проигрыш...</b>", parse_mode="HTML", reply_markup=menu()); del duels[uid]; await call.answer(); return
    await call.message.edit_text(f"⚔️ Урон: {p_dmg}\n🤖 Урон: {b_dmg}\n\n❤️ Ты: {d['player_hp']}\n🤖 Бот: {d['bot_hp']}", parse_mode="HTML", reply_markup=duel_kb())
    await call.answer()

@dp.callback_query(F.data == "duel_surrender")
async def cb_surrender(call: CallbackQuery):
    duels.pop(call.from_user.id, None)
    await call.message.edit_text("🏳️ Ты сдался.", reply_markup=menu())
    await call.answer()

# ---------- ФОЛЛБЭК ----------
@dp.message()
async def fallback(message: Message):
    await message.answer("Не понял 🤔 Вот меню!", reply_markup=menu())

async def main():
    print("Бот с DeepSeek запущен 🚀")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
