from aiogram import Router, F
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton

import database as db

router = Router()


def _posts_grid() -> InlineKeyboardMarkup:
    posts = db.get_all_posts()
    buttons = []
    row = []
    for p in posts:
        row.append(InlineKeyboardButton(text=p["title"], callback_data=f"post:{p['id']}"))
        if len(row) == 2:
            buttons.append(row)
            row = []
    if row:
        buttons.append(row)
    return InlineKeyboardMarkup(inline_keyboard=buttons)


@router.message(F.text == "📝 Yozuvlar")
async def show_posts(message: Message) -> None:
    posts = db.get_all_posts()
    if not posts:
        await message.answer("📭 Hozircha hech qanday yozuv mavjud emas.")
        return
    await message.answer(
        "📝 <b>Yozuvni tanlang:</b>",
        reply_markup=_posts_grid(),
        parse_mode="HTML",
    )


@router.callback_query(F.data.startswith("post:"))
async def send_post_detail(callback: CallbackQuery) -> None:
    post_id = int(callback.data.split(":")[1])
    post = db.get_post_by_id(post_id)

    if not post:
        await callback.answer("❌ Post topilmadi.", show_alert=True)
        return

    await callback.answer()

    text = f"📝 <b>{post['title']}</b>"
    if post["content"]:
        text += f"\n\n{post['content']}"

    if post["photo_file_id"]:
        await callback.message.answer_photo(
            photo=post["photo_file_id"],
            caption=text,
            parse_mode="HTML",
        )
    else:
        await callback.message.answer(text, parse_mode="HTML")
