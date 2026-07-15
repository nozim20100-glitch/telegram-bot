from aiogram import Router, F
from aiogram.filters import CommandStart
from aiogram.types import Message, ReplyKeyboardMarkup, KeyboardButton

router = Router()

menu = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text="📱 APKlar")],
        [KeyboardButton(text="ℹ️ Ma'lumot")]
    ],
    resize_keyboard=True
)


@router.message(CommandStart())
async def cmd_start(message: Message) -> None:
    user = message.from_user
    ism = user.full_name if user else "Foydalanuvchi"

    matn = (
        f"👋 Assalomu alaykum, {ism}!\n\n"
        "🤖 Botga xush kelibsiz!\n\n"
        "Kerakli bo'limni pastdagi menyudan tanlang."
    )

    await message.answer(matn, reply_markup=menu)


@router.message(F.text == "📱 APKlar")
async def apklar(message: Message):
    await message.answer(
        "📱 APKlar bo'limi.\n\n"
        "Hozircha APK qo'shilmagan."
    )


@router.message(F.text == "ℹ️ Ma'lumot")
async def malumot(message: Message):
    await message.answer(
        "ℹ️ Bu bot APK fayllarni tarqatish uchun yaratilgan."
    )