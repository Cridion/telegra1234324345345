import asyncio
import random
import os
import json
from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command, CommandStart
from aiogram.types import (
    Message, CallbackQuery,
    InlineKeyboardMarkup, InlineKeyboardButton,
)
from openai import AsyncOpenAI

TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY")

bot = Bot(token=TOKEN)
dp = Dispatcher()

ai_client = AsyncOpenAI(
    api_key=DEEPSEEK_API_KEY,
    base_url="https://api.deepseek.com"
)

chat_histories = {}
SYSTEM_PROMPT = {
    "role": "system",
    "content": "Ты — веселый и дружелюбный ИИ-помощник в Telegram. Отвечай кратко, с юмором и эмодзи."
}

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
        [InlineKeyboardButton(text="🐍 Змейка", callback_data="snake_start")],
        [InlineKeyboardButton(text="🕵️‍♂️ 2 правды и 1 ложь (ИИ)", callback_data="truth_theme")]
    ])

def truth_theme_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🪐 Космос", callback_data="truth_theme_space"),
         InlineKeyboardButton(text="🐾 Животные", callback_data="truth_theme_animals")],
        [InlineKeyboardButton(text="🧠 Психология", callback_data="truth_theme_psychology"),
         InlineKeyboardButton(text="📜 История", callback_data="truth_theme_history")],
        [InlineKeyboardButton(text="🔙 В меню", callback_data="back_to_menu")]
    ])

# ---------- ЛОГИКА И КЛАВИАТУРА ЗМЕЙКИ ----------
snake_games = {}

def snake_get_kb(uid: int) -> InlineKeyboardMarkup:
    game = snake_games.get(uid)
    if not game:
        return menu()

    body = game["body"]
    food = game["food"]
    
    kb = []
    for y in range(5):
        row = []
        for x in range(5):
            if (x, y) == body[0]:
                text = "🐍" 
            elif (x, y) in body:
                text = "🟩" 
            elif (x, y) == food:
                text = "🍎" 
            else:
                text = "⬛" 
                
            row.append(InlineKeyboardButton(text=text, callback_data="snake_ignore"))
        kb.append(row)

    kb.append([
        InlineKeyboardButton(text=" ", callback_data="snake_ignore"),
        InlineKeyboardButton(text="⬆️", callback_data="snake_up"),
        InlineKeyboardButton(text=" ", callback_data="snake_ignore")
    ])
    kb.append([
        InlineKeyboardButton(text="⬅️", callback_data="snake_left"),
        InlineKeyboardButton(text="⬇️", callback_data="snake_down"),
        InlineKeyboardButton(text="➡️", callback_data="snake_right")
    ])
    kb.append([InlineKeyboardButton(text="🔙 В меню", callback_data="back_to_menu")])
    
    return InlineKeyboardMarkup(inline_keyboard=kb)

def snake_spawn_food(body: list) -> tuple:
    while True:
        x, y = random.randint(0, 4), random.randint(0, 4)
        if (x, y) not in body:
            return (x, y)

# ---------- ФУНКЦИИ ИИ ----------
async def get_ai_response(user_id: int, text: str) -> str:
    if user_id not in chat_histories:
        chat_histories[user_id] = [SYSTEM_PROMPT]
    chat_histories[user_id].append({"role": "user", "content": text})
    if len(chat_histories[user_id]) > 11:
        chat_histories[user_id] = [chat_histories[user_id][0]] + chat_histories[user_id][-10:]
    try:
        response = await ai_client.chat.completions.create(
            model="deepseek-chat",
            messages=chat_histories[user_id],
            max_tokens=500
        )
        bot_reply = response.choices[0].message.content
        chat_histories[user_id].append({"role": "assistant", "content": bot_reply})
        return bot_reply
    except Exception:
        return "Упс, мои нейроны перегрелись 🤖"

async def generate_single_turn(prompt: str) -> str:
    try:
        response = await ai_client.chat.completions.create(
            model="deepseek-chat",
            messages=[{"role": "user", "content": prompt}],
            max_tokens=300
        )
        return response.choices[0].message.content
    except Exception:
        return "Упс, не смог придумать 🤖 Попробуйте еще раз."

async def generate_truth_game(theme_name: str) -> dict:
    prompt = f"""Придумай 3 коротких интересных факта на тему "{theme_name}". 
    2 факта должны быть правдой, а 1 — ложью. 
    Верни ответ СТРОГО в формате JSON без лишнего текста: 
    {{"fact1": "текст факта 1", "fact2": "текст факта 2", "fact3": "текст факта 3", "lie": 1}} 
    (где lie - это номер ложного факта от 1 до 3)."""
    try:
        response = await ai_client.chat.completions.create(
            model="deepseek-chat",
            messages=[{"role": "user", "content": prompt}],
            response_format={"type": "json_object"}
        )
        return json.loads(response.choices[0].message.content)
    except Exception:
        return None

# ---------- ХЕНДЛЕРЫ БАЗОВЫЕ ----------
@dp.message(CommandStart())
async def start(message: Message):
    chat_histories.pop(message.from_user.id, None)
    snake_games.pop(message.from_user.id, None)
    await message.answer(
        f"Привет, {message.from_user.first_name}! 👋\n\n"
        "Я — умный ИИ-бот. Нажимай кнопки или пиши мне вопросы!\n"
        "Команда /reset очищает память.",
        parse_mode="HTML", reply_markup=menu(),
    )

@dp.message(Command("reset"))
async def reset_memory(message: Message):
    chat_histories.pop(message.from_user.id, None)
    await message.answer("🧠 Память очищена!", reply_markup=menu())

@dp.message(F.text & ~F.text.startswith("/"))
async def ai_chat(message: Message):
    await bot.send_chat_action(chat_id=message.chat.id, action="typing")
    reply = await get_ai_response(message.from_user.id, message.text)
    await message.answer(reply, reply_markup=menu())

# ---------- ОБРАБОТКА КНОПОК (ГЕНЕРАЦИЯ) ----------
@dp.callback_query(F.data.in_({"fact", "joke", "compliment", "prediction", "quote", "who_am_i"}))
async def cb_content(call: CallbackQuery):
    prompts = {
        "fact": "Расскажи один интересный, малоизвестный и научно достоверный факт. Коротко, с эмодзи.",
        "joke": "Расскажи короткую, смешную шутку. Без вступлений.",
        "compliment": "Напиши искренний и креативный комплимент пользователю.",
        "prediction": "Придумай короткое, позитивное предсказание на сегодня.",
        "quote": "Приведи одну мотивирующую цитату известного человека и автора.",
        "who_am_i": "Придумай забавную роль для пользователя на сегодня. Напиши от 2-го лица ('Сегодня ты...')."
    }
    await call.message.edit_text("⏳ Генерирую...", reply_markup=None)
    await call.answer()
    response = await generate_single_turn(prompts.get(call.data))
    await call.message.edit_text(response, reply_markup=menu())

# ---------- ИГРА: ЗМЕЙКА ----------
@dp.callback_query(F.data == "snake_start")
async def cb_snake_start(call: CallbackQuery):
    uid = call.from_user.id
    snake_games[uid] = {
        "body": [(2, 2), (1, 2)], 
        "dir": "right", 
        "food": (4, 4), 
        "score": 0
    }
    snake_games[uid]["food"] = snake_spawn_food(snake_games[uid]["body"])
    
    await call.message.edit_text(
        "🐍 <b>Змейка (5х5)</b>\nУправляй змейкой и собирай яблоки!",
        parse_mode="HTML",
        reply_markup=snake_get_kb(uid)
    )
    await call.answer()

@dp.callback_query(F.data.startswith("snake_") & ~F.data.in_({"snake_start", "snake_ignore"}))
async def cb_snake_move(call: CallbackQuery):
    uid = call.from_user.id
    game = snake_games.get(uid)
    if not game:
        await call.answer("Игра устарела. Начни заново!", show_alert=True)
        return

    action = call.data.split("_")[1]
    body = game["body"]
    head = body[0]

    if action == "up" and game["dir"] != "down": game["dir"] = "up"
    elif action == "down" and game["dir"] != "up": game["dir"] = "down"
    elif action == "left" and game["dir"] != "right": game["dir"] = "left"
    elif action == "right" and game["dir"] != "left": game["dir"] = "right"

    dx, dy = 0, 0
    if game["dir"] == "up": dy = -1
    elif game["dir"] == "down": dy = 1
    elif game["dir"] == "left": dx = -1
    elif game["dir"] == "right": dx = 1

    new_head = (head[0] + dx, head[1] + dy)

    if not (0 <= new_head[0] < 5 and 0 <= new_head[1] < 5):
        await call.message.edit_text(f"💀 <b>Ты врезался в стену!</b>\nСчёт: {game['score']}", reply_markup=menu())
        del snake_games[uid]
        await call.answer()
        return

    if new_head in body[:-1]:
        await call.message.edit_text(f"💀 <b>Ты съел сам себя!</b>\nСчёт: {game['score']}", reply_markup=menu())
        del snake_games[uid]
        await call.answer()
        return

    body.insert(0, new_head)
    
    if new_head == game["food"]:
        game["score"] += 1
        game["food"] = snake_spawn_food(body)
    else:
        body.pop()

    try:
        await call.message.edit_reply_markup(reply_markup=snake_get_kb(uid))
    except Exception:
        pass 
    await call.answer()

@dp.callback_query(F.data == "snake_ignore")
async def cb_snake_ignore(call: CallbackQuery):
    await call.answer()

# ---------- ИГРА: 2 ПРАВДЫ И 1 ЛОЖЬ ----------
@dp.callback_query(F.data == "truth_theme")
async def cb_truth_theme(call: CallbackQuery):
    await call.message.edit_text("Выбери тему для игры 🕵️‍♂️", reply_markup=truth_theme_kb())
    await call.answer()

@dp.callback_query(F.data.startswith("truth_theme_"))
async def cb_truth_play(call: CallbackQuery):
    theme_code = call.data.split("_")[-1]
    themes = {"space": "Космос", "animals": "Животные", "psychology": "Психология", "history": "История"}
    theme_name = themes.get(theme_code, "Разное")
    
    await call.message.edit_text("⏳ ИИ придумывает факты...", reply_markup=None)
    await call.answer()
    
    game_data = await generate_truth_game(theme_name)
    if not game_data:
        await call.message.edit_text("Ошибка генерации. Попробуйте еще раз.", reply_markup=menu())
        return
        
    lie_idx = int(game_data["lie"])
    chat_histories[call.from_user.id + 100000] = lie_idx
    
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=f"1️⃣ {game_data['fact1']}", callback_data="guess_1")],
        [InlineKeyboardButton(text=f"2️⃣ {game_data['fact2']}", callback_data="guess_2")],
        [InlineKeyboardButton(text=f"3️⃣ {game_data['fact3']}", callback_data="guess_3")],
        [InlineKeyboardButton(text="🔙 В меню", callback_data="back_to_menu")]
    ])
    
    await call.message.edit_text(
        f"🕵️‍♂️ <b>Тема: {theme_name}</b>\n\nКакой из этих фактов — <b>ЛОЖЬ</b>?",
        parse_mode="HTML", reply_markup=kb
    )

@dp.callback_query(F.data.startswith("guess_"))
async def cb_guess(call: CallbackQuery):
    uid = call.from_user.id
    if (uid + 100000) not in chat_histories:
        await call.answer("Игра устарела!", show_alert=True)
        return
        
    user_guess = int(call.data.split("_")[-1])
    correct_lie = chat_histories[uid + 100000]
    
    if user_guess == correct_lie:
        result_text = "🎉 <b>Абсолютно верно! Ты раскусил ИИ!</b>"
    else:
        result_text = f"💀 <b>Не угадал!</b> Ложью был факт под номером <b>{correct_lie}</b>."
        
    del chat_histories[uid + 100000]
    await call.message.edit_text(result_text, parse_mode="HTML", reply_markup=menu())
    await call.answer()

# ---------- ПРОСТЫЕ РАЗВЛЕЧЕНИЯ ----------
@dp.callback_query(F.data == "dice")
async def cb_dice(call: CallbackQuery):
    await call.message.answer_dice(emoji="🎲")
    await call.answer()

@dp.callback_query(F.data == "coin")
async def cb_coin(call: CallbackQuery):
    await call.message.answer(f"🪙 {random.choice(['Орёл 🦅', 'Решка 🪙'])}!")
    await call.answer()

@dp.callback_query(F.data == "back_to_menu")
async def cb_back_menu(call: CallbackQuery):
    chat_histories.pop(call.from_user.id + 100000, None)
    snake_games.pop(call.from_user.id, None)
    await call.message.edit_text("Главное меню 👇", reply_markup=menu())
    await call.answer()

# ---------- ФОЛЛБЭК ----------
@dp.message()
async def fallback(message: Message):
    await message.answer("Не понял 🤔 Вот меню!", reply_markup=menu())

async def main():
    print("Бот запущен 🚀")
    await dp.start_polling(bot, drop_pending_updates=True)

if __name__ == "__main__":
    asyncio.run(main())
