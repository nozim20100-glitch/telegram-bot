from aiogram import Router, F
from aiogram.types import (
    Message,
    CallbackQuery,
    InlineKeyboardMarkup,
    InlineKeyboardButton,
)

from database import get_all_apks, get_apk_by_id

router = Router()

APK_MENU_TEXT = "📱 APKlar"


@router.message(F.text == APK_MENU_TEXT)
async def show_apk_list(message: Message) -> None:
    apks = get_all_apks()

    if not apks:
        await message.answer("📭 Hozircha hech qanday APK mavjud emas.")
        return

    buttons = [
        [InlineKeyboardButton(text=apk["name"], callback_data=f"apk:{apk['id']}")]
        for apk in apks
    ]
    keyboard = InlineKeyboardMarkup(inline_keyboard=buttons)

    await message.answer(
        "📱 <b>Mavjud APKlar ro'yxati:</b>\n\n"
        "Yuklab olish uchun APK nomiga bosing:",
        reply_markup=keyboard,
        parse_mode="HTML",
    )


@router.callback_query(F.data.startswith("apk:"))
async def send_apk_file(callback: CallbackQuery) -> None:
    apk_id = int(callback.data.split(":")[1])
    apk = get_apk_by_id(apk_id)

    if not apk:
        await callback.answer("❌ APK topilmadi.", show_alert=True)
        return

    await callback.message.answer_document(
        document=apk["file_id"],
        caption=f"📦 <b>{apk['name']}</b>\n\nYuklab olganingiz uchun rahmat!",
        parse_mode="HTML",
    )
    await callback.answer()
