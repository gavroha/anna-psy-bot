import logging
import os

from aiogram import Bot, F, Router
from aiogram.filters import CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, Message

router = Router()
log = logging.getLogger(__name__)

GREETING = (
    "Здравствуйте! Это бот-запись Анны Ковалёвой.\n\n"
    "Можно записаться на бесплатное знакомство — 30 минут, "
    "чтобы понять, подходим ли мы друг другу. Без обязательств.\n\n"
    "Демонстрационный макет: Анна вымышлена, заявка уйдёт автору демо."
)


class Booking(StatesGroup):
    name = State()
    contact = State()
    time = State()


@router.message(CommandStart())
async def on_start(message: Message, state: FSMContext) -> None:
    await state.clear()
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[[InlineKeyboardButton(text="Записаться на знакомство", callback_data="book")]]
    )
    await message.answer(GREETING, reply_markup=keyboard)


@router.callback_query(F.data == "book")
async def on_book(callback: CallbackQuery, state: FSMContext) -> None:
    await callback.answer()
    await state.set_state(Booking.name)
    await callback.message.answer("Как вас зовут? Можно имя и фамилию.")


@router.message(Booking.name)
async def on_name(message: Message, state: FSMContext) -> None:
    text = (message.text or "").strip()
    if not text:
        await message.answer("Напишите, пожалуйста, текстом — как вас зовут.")
        return
    await state.update_data(name=text)
    await state.set_state(Booking.contact)
    await message.answer("Как с вами связаться? Телефон или @username в Telegram.")


@router.message(Booking.contact)
async def on_contact(message: Message, state: FSMContext) -> None:
    text = (message.text or "").strip()
    if not text:
        await message.answer("Напишите, пожалуйста, текстом — телефон или @username.")
        return
    await state.update_data(contact=text)
    await state.set_state(Booking.time)
    await message.answer("Когда вам удобно? Можно пару вариантов — например, «вторник или среда после 18:00».")


@router.message(Booking.time)
async def on_time(message: Message, state: FSMContext, bot: Bot) -> None:
    text = (message.text or "").strip()
    if not text:
        await message.answer("Напишите, пожалуйста, текстом — когда вам удобно.")
        return
    data = await state.get_data()
    await state.clear()

    summary = (
        "Новая заявка с демо-сайта\n\n"
        f"Имя: {data['name']}\n"
        f"Контакт: {data['contact']}\n"
        f"Время: {text}"
    )
    if message.from_user.username:
        summary += f"\nTelegram: @{message.from_user.username} (id {message.from_user.id})"
    else:
        summary += f"\nTelegram: id {message.from_user.id}"

    delivered = False
    owner = os.environ.get("OWNER_ID")
    if owner:
        try:
            await bot.send_message(int(owner), summary)
            delivered = True
        except Exception:
            log.exception("Не удалось отправить заявку владельцу")
    else:
        log.warning("OWNER_ID не задан — заявка не отправлена")

    if delivered:
        await message.answer("Спасибо! Заявка отправлена. Анна напишет вам, чтобы подтвердить время.")
    else:
        await message.answer(
            "Спасибо! Я записала ваши ответы, но передать заявку сейчас не получилось. "
            "Попробуйте, пожалуйста, чуть позже."
        )
