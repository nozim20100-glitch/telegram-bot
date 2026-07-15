from aiogram import Router
from aiogram.filters import CommandStart
from aiogram.types import Message

router = Router()


@router.message(CommandStart())
async def cmd_start(message: Message) -> None:
    """
    /start buyrug'i kelganda foydalanuvchini salomlaydi.
    """
    user = message.from_user
    ism = user.full_name if user else "Foydalanuvchi"

    matn = (
        f"👋 Assalomu alaykum, {ism}!\n\n"
        "🤖 Botga xush kelibsiz!\n\n"
        "Ushbu bot O'zbek tilida ishlaydi. "
        "Yordam uchun /help buyrug'ini yuboring."
    )

    await message.answer(matn)
