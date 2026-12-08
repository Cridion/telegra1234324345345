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

def menu() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🎲 Факт", callback_data="fact"),
         InlineKeyboardButton(text="😄 Шутка", callback_data="joke")],
        [InlineKeyboardButton(text="💐 Комплимент", callback_data="compliment"),
         InlineKeyboardButton(text="🔮 Предсказание", callback_data="prediction")],
        [InlineKeyboardButton(text="🎲 Кубик", callback_data="dice"),
         InlineKeyboardButton(text="🪙 Монетка", callback_data="coin")],
        [InlineKeyboardButton(text="⚔️ Дуэль с ботом", callback_data="duel")],
    ])

def duel_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="⚔️ Атаковать", callback_data="duel_attack")],
        [InlineKeyboardButton(text="🏳️ Сдаться", callback_data="duel_surrender")],
    ])

duels = {}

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

@dp.callback_query(F.data.in_({"fact", "joke", "compliment", "prediction"}))
async def cb_content(call: CallbackQuery):
    mapping = {
        "fact": ("🎲 ", FACTS),
        "joke": ("😄 ", JOKES),
        "compliment": ("💐 ", COMPLIMENTS),
        "prediction": ("", PREDICTIONS),
    }
    prefix, pool = mapping[call.data]
    await call.message.answer(prefix + random.choice(pool))
    await call.answer()

@dp.callback_query(F.data == "dice")
async def cb_dice(call: CallbackQuery):
    await call.message.answer_dice(emoji="🎲")
    await call.answer()

@dp.callback_query(F.data == "coin")
async def cb_coin(call: CallbackQuery):
    await call.message.answer(f"🪙 {random.choice(['Орёл 🦅', 'Решка 🪙'])}!")
    await call.answer()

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

@dp.message()
async def fallback(message: Message):
    await message.answer("Не понял 🤔 Вот меню!", reply_markup=menu())

async def main():
    print("Бот запущен 🚀")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())