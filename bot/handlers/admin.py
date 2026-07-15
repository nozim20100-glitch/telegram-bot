from aiogram import Router, F
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import Message, CallbackQuery

import database as db
from keyboards import (
    ADMIN_PANEL_KB,
    categories_inline,
    apks_inline,
    apk_edit_fields_inline,
    confirm_delete_inline,
)

ADMIN_ID = 8639222385
router = Router()


def is_admin(user_id: int) -> bool:
    return user_id == ADMIN_ID


async def show_panel(target: Message | CallbackQuery, text: str = "⚙️ <b>Admin panel</b>") -> None:
    """Panel xabarini yangilaydi yoki yangi yuboradi."""
    if isinstance(target, CallbackQuery):
        await target.message.edit_text(text, reply_markup=ADMIN_PANEL_KB, parse_mode="HTML")
        await target.answer()
    else:
        await target.answer(text, reply_markup=ADMIN_PANEL_KB, parse_mode="HTML")


# ─── FSM States ───────────────────────────────────────────────────────────────

class CategoryState(StatesGroup):
    waiting_name = State()


class AddApkState(StatesGroup):
    select_category  = State()
    waiting_file     = State()
    waiting_name     = State()
    waiting_desc     = State()
    waiting_video    = State()


class EditApkState(StatesGroup):
    select_apk    = State()
    select_field  = State()
    waiting_value = State()
    select_cat    = State()


class DeleteApkState(StatesGroup):
    select_apk = State()


class AddVideoState(StatesGroup):
    select_apk    = State()
    waiting_video = State()


class AddDescState(StatesGroup):
    select_apk   = State()
    waiting_desc = State()


# ─── /admin ──────────────────────────────────────────────────────────────────

@router.message(Command("admin"))
async def cmd_admin(message: Message, state: FSMContext) -> None:
    if not is_admin(message.from_user.id):
        await message.answer("⛔ Sizda ruxsat yo'q.")
        return
    await state.clear()
    await show_panel(message)


# Panel tugmalari callback
@router.callback_query(F.data == "ap:cancel")
async def panel_cancel(callback: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    await show_panel(callback)


# ─── 📂 Kategoriya yaratish ──────────────────────────────────────────────────

@router.callback_query(F.data == "ap:addcat")
async def cb_addcat(callback: CallbackQuery, state: FSMContext) -> None:
    if not is_admin(callback.from_user.id):
        return
    await state.set_state(CategoryState.waiting_name)
    await callback.message.edit_text(
        "📂 <b>Kategoriya yaratish</b>\n\nNomini yozing:",
        parse_mode="HTML",
    )
    await callback.answer()


@router.message(CategoryState.waiting_name, F.text)
async def save_category(message: Message, state: FSMContext) -> None:
    name = message.text.strip()
    ok = db.add_category(name)
    await state.clear()
    msg = f"✅ <b>{name}</b> kategoriyasi yaratildi!" if ok else f"⚠️ <b>{name}</b> allaqachon mavjud."
    await message.answer(msg, parse_mode="HTML")
    await show_panel(message)


# ─── ➕ APK qo'shish ──────────────────────────────────────────────────────────

@router.callback_query(F.data == "ap:addapk")
async def cb_addapk(callback: CallbackQuery, state: FSMContext) -> None:
    if not is_admin(callback.from_user.id):
        return
    cats = db.get_all_categories()
    if not cats:
        await callback.answer("Avval kategoriya yarating!", show_alert=True)
        return
    await state.set_state(AddApkState.select_category)
    await callback.message.edit_text(
        "➕ <b>APK qo'shish</b>\n\nKategoriyani tanlang:",
        reply_markup=categories_inline("addcat"),
        parse_mode="HTML",
    )
    await callback.answer()


@router.callback_query(AddApkState.select_category, F.data.startswith("addcat:"))
async def apk_cat_chosen(callback: CallbackQuery, state: FSMContext) -> None:
    cat_id = int(callback.data.split(":")[1])
    cat = db.get_category_by_id(cat_id)
    await state.update_data(category_id=cat_id)
    await state.set_state(AddApkState.waiting_file)
    await callback.message.edit_text(
        f"📂 Kategoriya: <b>{cat['name']}</b>\n\n📦 .apk faylini yuboring:",
        parse_mode="HTML",
    )
    await callback.answer()


@router.message(AddApkState.waiting_file, F.document)
async def apk_file_in(message: Message, state: FSMContext) -> None:
    if not message.document.file_name.lower().endswith(".apk"):
        await message.answer("❌ Faqat .apk fayl yuboring.")
        return
    await state.update_data(file_id=message.document.file_id)
    await state.set_state(AddApkState.waiting_name)
    await message.answer("✅ Fayl qabul qilindi!\n\n📝 APK nomini kiriting:")


@router.message(AddApkState.waiting_file)
async def apk_file_bad(message: Message) -> None:
    await message.answer("❌ .apk fayl yuboring.")


@router.message(AddApkState.waiting_name, F.text)
async def apk_name_in(message: Message, state: FSMContext) -> None:
    await state.update_data(name=message.text.strip())
    await state.set_state(AddApkState.waiting_desc)
    await message.answer("📄 Tavsif kiriting  |  /skip — o'tkazish")


@router.message(AddApkState.waiting_desc, F.text)
async def apk_desc_in(message: Message, state: FSMContext) -> None:
    await state.update_data(description=None if message.text.strip() == "/skip" else message.text.strip())
    await state.set_state(AddApkState.waiting_video)
    await message.answer("🎥 Video yuboring  |  /skip — o'tkazish")


@router.message(AddApkState.waiting_video, F.video)
async def apk_video_in(message: Message, state: FSMContext) -> None:
    await state.update_data(video_file_id=message.video.file_id)
    await _finish_add(message, state)


@router.message(AddApkState.waiting_video, F.text)
async def apk_video_skip(message: Message, state: FSMContext) -> None:
    await state.update_data(video_file_id=None)
    await _finish_add(message, state)


async def _finish_add(message: Message, state: FSMContext) -> None:
    d = await state.get_data()
    db.add_apk(d["name"], d["file_id"], d.get("category_id"), d.get("description"), d.get("video_file_id"))
    await state.clear()
    await message.answer(f"✅ <b>{d['name']}</b> saqlandi!", parse_mode="HTML")
    await show_panel(message)


# ─── ✏️ APK tahrirlash ────────────────────────────────────────────────────────

@router.callback_query(F.data == "ap:edit")
async def cb_edit(callback: CallbackQuery, state: FSMContext) -> None:
    if not is_admin(callback.from_user.id):
        return
    if not db.get_all_apks():
        await callback.answer("Bazada APK yo'q.", show_alert=True)
        return
    await state.set_state(EditApkState.select_apk)
    await callback.message.edit_text(
        "✏️ <b>Tahrirlash</b>\n\nAPKni tanlang:",
        reply_markup=apks_inline("editapk"),
        parse_mode="HTML",
    )
    await callback.answer()


@router.callback_query(EditApkState.select_apk, F.data.startswith("editapk:"))
async def edit_apk_chosen(callback: CallbackQuery, state: FSMContext) -> None:
    apk_id = int(callback.data.split(":")[1])
    apk = db.get_apk_by_id(apk_id)
    await state.update_data(apk_id=apk_id)
    await state.set_state(EditApkState.select_field)
    await callback.message.edit_text(
        f"✏️ <b>{apk['name']}</b>\n\nNimani o'zgartirish kerak?",
        reply_markup=apk_edit_fields_inline(apk_id),
        parse_mode="HTML",
    )
    await callback.answer()


@router.callback_query(EditApkState.select_field, F.data.startswith("ef:"))
async def edit_field_chosen(callback: CallbackQuery, state: FSMContext) -> None:
    _, apk_id, field = callback.data.split(":")
    await state.update_data(apk_id=int(apk_id), field=field)

    if field == "category_id":
        await state.set_state(EditApkState.select_cat)
        await callback.message.edit_text("📂 Yangi kategoriyani tanlang:", reply_markup=categories_inline("editcat"))
    elif field == "file_id":
        await state.set_state(EditApkState.waiting_value)
        await callback.message.edit_text("📦 Yangi .apk faylini yuboring:")
    elif field == "video_file_id":
        await state.set_state(EditApkState.waiting_value)
        await callback.message.edit_text("🎥 Yangi videoni yuboring:")
    else:
        prompts = {"name": "📝 Yangi nomni kiriting:", "description": "📄 Yangi tavsifni kiriting:"}
        await state.set_state(EditApkState.waiting_value)
        await callback.message.edit_text(prompts.get(field, "Yangi qiymat kiriting:"))
    await callback.answer()


@router.callback_query(EditApkState.select_cat, F.data.startswith("editcat:"))
async def edit_cat_chosen(callback: CallbackQuery, state: FSMContext) -> None:
    cat_id = int(callback.data.split(":")[1])
    d = await state.get_data()
    db.update_apk_field(d["apk_id"], "category_id", cat_id)
    cat = db.get_category_by_id(cat_id)
    await state.clear()
    await callback.message.edit_text(f"✅ Kategoriya → <b>{cat['name']}</b>", parse_mode="HTML")
    await callback.answer()
    await show_panel(callback)


@router.message(EditApkState.waiting_value, F.document)
async def edit_file_in(message: Message, state: FSMContext) -> None:
    if not message.document.file_name.lower().endswith(".apk"):
        await message.answer("❌ Faqat .apk fayl yuboring.")
        return
    d = await state.get_data()
    db.update_apk_field(d["apk_id"], "file_id", message.document.file_id)
    await state.clear()
    await message.answer("✅ APK fayl yangilandi!")
    await show_panel(message)


@router.message(EditApkState.waiting_value, F.video)
async def edit_video_in(message: Message, state: FSMContext) -> None:
    d = await state.get_data()
    db.update_apk_field(d["apk_id"], "video_file_id", message.video.file_id)
    await state.clear()
    await message.answer("✅ Video yangilandi!")
    await show_panel(message)


@router.message(EditApkState.waiting_value, F.text)
async def edit_text_in(message: Message, state: FSMContext) -> None:
    d = await state.get_data()
    db.update_apk_field(d["apk_id"], d["field"], message.text.strip())
    await state.clear()
    await message.answer("✅ Yangilandi!")
    await show_panel(message)


# ─── 🗑 O'chirish ─────────────────────────────────────────────────────────────

@router.callback_query(F.data == "ap:delete")
async def cb_delete(callback: CallbackQuery, state: FSMContext) -> None:
    if not is_admin(callback.from_user.id):
        return
    if not db.get_all_apks():
        await callback.answer("Bazada APK yo'q.", show_alert=True)
        return
    await state.set_state(DeleteApkState.select_apk)
    await callback.message.edit_text(
        "🗑 <b>O'chirish</b>\n\nAPKni tanlang:",
        reply_markup=apks_inline("delapk"),
        parse_mode="HTML",
    )
    await callback.answer()


@router.callback_query(DeleteApkState.select_apk, F.data.startswith("delapk:"))
async def delete_apk_chosen(callback: CallbackQuery, state: FSMContext) -> None:
    apk_id = int(callback.data.split(":")[1])
    apk = db.get_apk_by_id(apk_id)
    await state.clear()
    await callback.message.edit_text(
        f"⚠️ <b>{apk['name']}</b> o'chirilsinmi?",
        reply_markup=confirm_delete_inline(apk_id),
        parse_mode="HTML",
    )
    await callback.answer()


@router.callback_query(F.data.startswith("delconfirm:"))
async def delete_confirmed(callback: CallbackQuery) -> None:
    apk_id = int(callback.data.split(":")[1])
    apk = db.get_apk_by_id(apk_id)
    name = apk["name"] if apk else "APK"
    db.delete_apk(apk_id)
    await callback.message.edit_text(f"🗑 <b>{name}</b> o'chirildi.", parse_mode="HTML")
    await callback.answer("O'chirildi!")
    await show_panel(callback)


# ─── 🎥 Video qo'shish ────────────────────────────────────────────────────────

@router.callback_query(F.data == "ap:video")
async def cb_video(callback: CallbackQuery, state: FSMContext) -> None:
    if not is_admin(callback.from_user.id):
        return
    if not db.get_all_apks():
        await callback.answer("Bazada APK yo'q.", show_alert=True)
        return
    await state.set_state(AddVideoState.select_apk)
    await callback.message.edit_text(
        "🎥 <b>Video qo'shish</b>\n\nAPKni tanlang:",
        reply_markup=apks_inline("vidapk"),
        parse_mode="HTML",
    )
    await callback.answer()


@router.callback_query(AddVideoState.select_apk, F.data.startswith("vidapk:"))
async def video_apk_chosen(callback: CallbackQuery, state: FSMContext) -> None:
    apk_id = int(callback.data.split(":")[1])
    await state.update_data(apk_id=apk_id)
    await state.set_state(AddVideoState.waiting_video)
    await callback.message.edit_text("🎥 Videoni yuboring:")
    await callback.answer()


@router.message(AddVideoState.waiting_video, F.video)
async def video_in(message: Message, state: FSMContext) -> None:
    d = await state.get_data()
    db.update_apk_field(d["apk_id"], "video_file_id", message.video.file_id)
    await state.clear()
    await message.answer("✅ Video qo'shildi!")
    await show_panel(message)


@router.message(AddVideoState.waiting_video)
async def video_bad(message: Message) -> None:
    await message.answer("❌ Video yuboring.")


# ─── 📝 Tavsif qo'shish ──────────────────────────────────────────────────────

@router.callback_query(F.data == "ap:desc")
async def cb_desc(callback: CallbackQuery, state: FSMContext) -> None:
    if not is_admin(callback.from_user.id):
        return
    if not db.get_all_apks():
        await callback.answer("Bazada APK yo'q.", show_alert=True)
        return
    await state.set_state(AddDescState.select_apk)
    await callback.message.edit_text(
        "📝 <b>Tavsif qo'shish</b>\n\nAPKni tanlang:",
        reply_markup=apks_inline("descapk"),
        parse_mode="HTML",
    )
    await callback.answer()


@router.callback_query(AddDescState.select_apk, F.data.startswith("descapk:"))
async def desc_apk_chosen(callback: CallbackQuery, state: FSMContext) -> None:
    apk_id = int(callback.data.split(":")[1])
    await state.update_data(apk_id=apk_id)
    await state.set_state(AddDescState.waiting_desc)
    await callback.message.edit_text("📝 Tavsifni kiriting:")
    await callback.answer()


@router.message(AddDescState.waiting_desc, F.text)
async def desc_in(message: Message, state: FSMContext) -> None:
    d = await state.get_data()
    db.update_apk_field(d["apk_id"], "description", message.text.strip())
    await state.clear()
    await message.answer("✅ Tavsif qo'shildi!")
    await show_panel(message)
