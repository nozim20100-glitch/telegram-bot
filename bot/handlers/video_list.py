from aiogram import Router, F
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton

import database as db

router = Router()


def _videos_grid() -> InlineKeyboardMarkup:
    videos = db.get_all_videos()
    buttons = []
    row = []
    for v in videos:
        row.append(InlineKeyboardButton(text=v["title"], callback_data=f"vid:{v['id']}"))
        if len(row) == 2:
            buttons.append(row)
            row = []
    if row:
        buttons.append(row)
    return InlineKeyboardMarkup(inline_keyboard=buttons)


@router.message(F.text == "🎬 Videolar")
async def show_videos(message: Message) -> None:
    videos = db.get_all_videos()
    if not videos:
        await message.answer("📭 Hozircha hech qanday video mavjud emas.")
        return
    await message.answer(
        "🎬 <b>Videoni tanlang:</b>",
        reply_markup=_videos_grid(),
        parse_mode="HTML",
    )


@router.callback_query(F.data.startswith("vid:"))
async def send_video_detail(callback: CallbackQuery) -> None:
    vid_id = int(callback.data.split(":")[1])
    vid = db.get_video_by_id(vid_id)

    if not vid:
        await callback.answer("❌ Video topilmadi.", show_alert=True)
        return

    await callback.answer()

    caption = f"🎬 <b>{vid['title']}</b>"
    if vid["description"]:
        caption += f"\n\n📄 {vid['description']}"

    await callback.message.answer_video(
        video=vid["file_id"],
        caption=caption,
        parse_mode="HTML",
    )
