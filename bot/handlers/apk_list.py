from aiogram import Router, F
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton

import database as db

router = Router()


def _grid(items: list, callback_prefix: str, name_key: str = "name", id_key: str = "id") -> list:
    """Elementlarni 2 ustunli grid qatorlarga ajratadi."""
    buttons = []
    row = []
    for item in items:
        row.append(InlineKeyboardButton(text=item[name_key], callback_data=f"{callback_prefix}:{item[id_key]}"))
        if len(row) == 2:
            buttons.append(row)
            row = []
    if row:
        buttons.append(row)
    return buttons


def _apks_in_cat_inline(category_id: int) -> InlineKeyboardMarkup:
    apks = db.get_apks_by_category(category_id)
    buttons = _grid(apks, "apk")
    buttons.append([InlineKeyboardButton(text="🔙 Orqaga", callback_data="backtocats")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def _categories_inline() -> InlineKeyboardMarkup:
    cats = db.get_all_categories()
    buttons = _grid(cats, "cat")
    return InlineKeyboardMarkup(inline_keyboard=buttons)


@router.message(F.text == "📱 APKlar")
async def show_categories(message: Message) -> None:
    cats = db.get_all_categories()
    if not cats:
        await message.answer("📭 Hozircha hech qanday APK mavjud emas.")
        return
    await message.answer(
        "📂 <b>Kategoriyani tanlang:</b>",
        reply_markup=_categories_inline(),
        parse_mode="HTML",
    )


@router.callback_query(F.data == "backtocats")
async def back_to_categories(callback: CallbackQuery) -> None:
    cats = db.get_all_categories()
    if not cats:
        await callback.message.edit_text("📭 Kategoriyalar mavjud emas.")
        return
    await callback.message.edit_text(
        "📂 <b>Kategoriyani tanlang:</b>",
        reply_markup=_categories_inline(),
        parse_mode="HTML",
    )
    await callback.answer()


@router.callback_query(F.data.startswith("cat:"))
async def show_apks_in_category(callback: CallbackQuery) -> None:
    cat_id = int(callback.data.split(":")[1])
    cat = db.get_category_by_id(cat_id)
    apks = db.get_apks_by_category(cat_id)

    if not apks:
        await callback.answer("Bu kategoriyada APK yo'q.", show_alert=True)
        return

    await callback.message.edit_text(
        f"📂 <b>{cat['name']}</b>\n\nAPKni tanlang:",
        reply_markup=_apks_in_cat_inline(cat_id),
        parse_mode="HTML",
    )
    await callback.answer()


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
