from aiogram import Router, F
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton

import database as db

router = Router()


def _all_apks_grid() -> InlineKeyboardMarkup:
    """Barcha APKlarni 2 ustunli grid ko'rinishida chiqaradi."""
    apks = db.get_all_apks()
    buttons = []
    row = []
    for apk in apks:
        row.append(InlineKeyboardButton(text=apk["name"], callback_data=f"apk:{apk['id']}"))
        if len(row) == 2:
            buttons.append(row)
            row = []
    if row:
        buttons.append(row)
    return InlineKeyboardMarkup(inline_keyboard=buttons)


@router.message(F.text == "📱 APKlar")
async def show_all_apks(message: Message) -> None:
    apks = db.get_all_apks()
    if not apks:
        await message.answer("📭 Hozircha hech qanday APK mavjud emas.")
        return
    await message.answer(
        "📱 <b>APKni tanlang:</b>",
        reply_markup=_all_apks_grid(),
        parse_mode="HTML",
    )


@router.callback_query(F.data.startswith("apk:"))
async def send_apk_detail(callback: CallbackQuery) -> None:
    apk_id = int(callback.data.split(":")[1])
    apk = db.get_apk_by_id(apk_id)

    if not apk:
        await callback.answer("❌ APK topilmadi.", show_alert=True)
        return

    await callback.answer()

    # Tavsif
    if apk["description"]:
        await callback.message.answer(
            f"📦 <b>{apk['name']}</b>\n\n📄 {apk['description']}",
            parse_mode="HTML",
        )

    # Video
    if apk["video_file_id"]:
        await callback.message.answer_video(
            video=apk["video_file_id"],
            caption=f"🎥 <b>{apk['name']}</b>",
            parse_mode="HTML",
        )

    # APK fayl
    await callback.message.answer_document(
        document=apk["file_id"],
        caption=f"📥 <b>{apk['name']}</b>\nYuklab olganingiz uchun rahmat! 🙏",
        parse_mode="HTML",
    )
