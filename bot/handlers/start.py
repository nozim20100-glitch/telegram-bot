from aiogram import Router
from aiogram.filters import CommandStart
from aiogram.types import Message, ReplyKeyboardMarkup, KeyboardButton

router = Router()

MAIN_KEYBOARD = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text="📱 APKlar")],
    ],
    resize_keyboard=True,
)


@router.message(CommandStart())
async def cmd_start(message: Message) -> None:
    user = message.from_user
    ism = user.full_name if user else "Foydalanuvchi"

    matn = (
        f"👋 Assalomu alaykum, <b>{ism}</b>!\n\n"
        "🤖 Botga xush kelibsiz!\n\n"
        "📱 Quyidagi menyudan APKlarni yuklab olishingiz mumkin."
    )

    await message.answer(matn, reply_markup=MAIN_KEYBOARD, parse_mode="HTML")
