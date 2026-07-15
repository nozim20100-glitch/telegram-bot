from aiogram import Router, F
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import Message, CallbackQuery

import database as db
from keyboards import (
    ADMIN_KEYBOARD,
    main_keyboard,
    categories_inline,
    apks_inline,
    apk_edit_fields_inline,
    confirm_delete_inline,
)

ADMIN_ID = 8639222385
router = Router()


def admin_only(message: Message) -> bool:
    return message.from_user is not None and message.from_user.id == ADMIN_ID


# ─── FSM States ───────────────────────────────────────────────────────────────

class CategoryState(StatesGroup):
    waiting_for_name = State()


class AddApkState(StatesGroup):
    select_category = State()
    waiting_for_file = State()
    waiting_for_name = State()
    waiting_for_description = State()
    waiting_for_video = State()


class EditApkState(StatesGroup):
    select_apk    = State()
    select_field  = State()
    waiting_value = State()
    select_cat    = State()


class DeleteApkState(StatesGroup):
    select_apk = State()


class AddVideoState(StatesGroup):
    select_apk     = State()
    waiting_video  = State()


class AddDescState(StatesGroup):
    select_apk  = State()
    waiting_desc = State()


# ─── Admin panel kirish ───────────────────────────────────────────────────────

@router.message(F.text == "⚙️ Admin panel")
async def open_admin_panel(message: Message) -> None:
    if not admin_only(message):
        return
    await message.answer("⚙️ <b>Admin panel</b>", reply_markup=ADMIN_KEYBOARD, parse_mode="HTML")


@router.message(F.text == "🔙 Orqaga")
async def back_to_main(message: Message, state: FSMContext) -> None:
    await state.clear()
    await message.answer("🏠 Asosiy menyu", reply_markup=main_keyboard(message.from_user.id))


@router.message(Command("cancel"))
async def cmd_cancel(message: Message, state: FSMContext) -> None:
    await state.clear()
    await message.answer("❌ Amal bekor qilindi.", reply_markup=ADMIN_KEYBOARD)


# ─── 📂 Kategoriya yaratish ──────────────────────────────────────────────────

@router.message(F.text == "📂 Kategoriya yaratish")
async def start_add_category(message: Message, state: FSMContext) -> None:
    if not admin_only(message):
        return
    await state.set_state(CategoryState.waiting_for_name)
    await message.answer("📂 Yangi kategoriya nomini kiriting:\n\n/cancel — bekor qilish")


@router.message(CategoryState.waiting_for_name, F.text)
async def save_category(message: Message, state: FSMContext) -> None:
    name = message.text.strip()
    ok = db.add_category(name)
    await state.clear()
    if ok:
        await message.answer(f"✅ <b>{name}</b> kategoriyasi yaratildi!", parse_mode="HTML", reply_markup=ADMIN_KEYBOARD)
    else:
        await message.answer(f"⚠️ <b>{name}</b> kategoriyasi allaqachon mavjud.", parse_mode="HTML", reply_markup=ADMIN_KEYBOARD)


# ─── ➕ APK qo'shish ──────────────────────────────────────────────────────────

@router.message(F.text == "➕ APK qo'shish")
async def start_add_apk(message: Message, state: FSMContext) -> None:
    if not admin_only(message):
        return
    cats = db.get_all_categories()
    if not cats:
        await message.answer("⚠️ Avval kamida bitta kategoriya yarating (📂 Kategoriya yaratish).")
        return
    await state.set_state(AddApkState.select_category)
    await message.answer("📂 Kategoriyani tanlang:", reply_markup=categories_inline("addcat"))


@router.callback_query(AddApkState.select_category, F.data.startswith("addcat:"))
async def apk_category_selected(callback: CallbackQuery, state: FSMContext) -> None:
    cat_id = int(callback.data.split(":")[1])
    cat = db.get_category_by_id(cat_id)
    await state.update_data(category_id=cat_id)
    await state.set_state(AddApkState.waiting_for_file)
    await callback.message.edit_text(
        f"✅ Kategoriya: <b>{cat['name']}</b>\n\n📦 Endi .apk faylini yuboring:",
        parse_mode="HTML",
    )
    await callback.answer()


@router.message(AddApkState.waiting_for_file, F.document)
async def apk_file_received(message: Message, state: FSMContext) -> None:
    doc = message.document
    if not doc.file_name or not doc.file_name.lower().endswith(".apk"):
        await message.answer("❌ Faqat .apk kengaytmali fayl yuboring.")
        return
    await state.update_data(file_id=doc.file_id)
    await state.set_state(AddApkState.waiting_for_name)
    await message.answer("✅ Fayl qabul qilindi!\n\n📝 APK nomini kiriting:")


@router.message(AddApkState.waiting_for_file)
async def apk_file_wrong(message: Message) -> None:
    await message.answer("❌ .apk fayl yuboring yoki /cancel bilan bekor qiling.")


@router.message(AddApkState.waiting_for_name, F.text)
async def apk_name_received(message: Message, state: FSMContext) -> None:
    await state.update_data(name=message.text.strip())
    await state.set_state(AddApkState.waiting_for_description)
    await message.answer(
        "📄 APK uchun tavsif kiriting.\n\n"
        "O'tkazib yuborish uchun /skip yuboring."
    )


@router.message(AddApkState.waiting_for_description, F.text)
async def apk_desc_received(message: Message, state: FSMContext) -> None:
    if message.text.strip() == "/skip":
        await state.update_data(description=None)
    else:
        await state.update_data(description=message.text.strip())
    await state.set_state(AddApkState.waiting_for_video)
    await message.answer(
        "🎥 Video yuboring (ixtiyoriy).\n\n"
        "O'tkazib yuborish uchun /skip yuboring."
    )


@router.message(AddApkState.waiting_for_video, F.video)
async def apk_video_received(message: Message, state: FSMContext) -> None:
    await state.update_data(video_file_id=message.video.file_id)
    await _save_new_apk(message, state)


@router.message(AddApkState.waiting_for_video, F.text)
async def apk_video_skipped(message: Message, state: FSMContext) -> None:
    await state.update_data(video_file_id=None)
    await _save_new_apk(message, state)


async def _save_new_apk(message: Message, state: FSMContext) -> None:
    data = await state.get_data()
    db.add_apk(
        name=data["name"],
        file_id=data["file_id"],
        category_id=data.get("category_id"),
        description=data.get("description"),
        video_file_id=data.get("video_file_id"),
    )
    await state.clear()
    await message.answer(
        f"✅ <b>{data['name']}</b> APK muvaffaqiyatli saqlandi!",
        parse_mode="HTML",
        reply_markup=ADMIN_KEYBOARD,
    )


# ─── ✏️ APK tahrirlash ────────────────────────────────────────────────────────

@router.message(F.text == "✏️ APK tahrirlash")
async def start_edit_apk(message: Message, state: FSMContext) -> None:
    if not admin_only(message):
        return
    apks = db.get_all_apks()
    if not apks:
        await message.answer("📭 Bazada APK mavjud emas.")
        return
    await state.set_state(EditApkState.select_apk)
    await message.answer("✏️ Qaysi APKni tahrirlaysiz?", reply_markup=apks_inline("editapk"))


@router.callback_query(EditApkState.select_apk, F.data.startswith("editapk:"))
async def edit_apk_selected(callback: CallbackQuery, state: FSMContext) -> None:
    apk_id = int(callback.data.split(":")[1])
    apk = db.get_apk_by_id(apk_id)
    await state.update_data(apk_id=apk_id)
    await state.set_state(EditApkState.select_field)
    await callback.message.edit_text(
        f"✏️ <b>{apk['name']}</b> — qaysi maydonni o'zgartirasiz?",
        reply_markup=apk_edit_fields_inline(apk_id),
        parse_mode="HTML",
    )
    await callback.answer()


@router.callback_query(F.data == "editcancel")
async def edit_cancel(callback: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    await callback.message.edit_text("❌ Tahrirlash bekor qilindi.")
    await callback.answer()


@router.callback_query(EditApkState.select_field, F.data.startswith("editfield:"))
async def edit_field_selected(callback: CallbackQuery, state: FSMContext) -> None:
    _, apk_id, field = callback.data.split(":")
    apk_id = int(apk_id)
    await state.update_data(apk_id=apk_id, field=field)

    if field == "category_id":
        await state.set_state(EditApkState.select_cat)
        await callback.message.edit_text(
            "📂 Yangi kategoriyani tanlang:", reply_markup=categories_inline("editcat")
        )
    elif field == "file_id":
        await state.set_state(EditApkState.waiting_value)
        await callback.message.edit_text("📦 Yangi .apk faylini yuboring:")
    elif field == "video_file_id":
        await state.set_state(EditApkState.waiting_value)
        await callback.message.edit_text("🎥 Yangi videoni yuboring:")
    else:
        prompts = {"name": "📝 Yangi nomni kiriting:", "description": "📄 Yangi tavsifni kiriting:"}
        await state.set_state(EditApkState.waiting_value)
        await callback.message.edit_text(prompts.get(field, "Yangi qiymatni kiriting:"))
    await callback.answer()


@router.callback_query(EditApkState.select_cat, F.data.startswith("editcat:"))
async def edit_cat_selected(callback: CallbackQuery, state: FSMContext) -> None:
    cat_id = int(callback.data.split(":")[1])
    data = await state.get_data()
    db.update_apk_field(data["apk_id"], "category_id", cat_id)
    await state.clear()
    cat = db.get_category_by_id(cat_id)
    await callback.message.edit_text(f"✅ Kategoriya <b>{cat['name']}</b> ga o'zgartirildi!", parse_mode="HTML")
    await callback.answer()


@router.message(EditApkState.waiting_value, F.document)
async def edit_apk_file(message: Message, state: FSMContext) -> None:
    doc = message.document
    if not doc.file_name or not doc.file_name.lower().endswith(".apk"):
        await message.answer("❌ Faqat .apk fayl yuboring.")
        return
    data = await state.get_data()
    db.update_apk_field(data["apk_id"], "file_id", doc.file_id)
    await state.clear()
    await message.answer("✅ APK fayl yangilandi!", reply_markup=ADMIN_KEYBOARD)


@router.message(EditApkState.waiting_value, F.video)
async def edit_apk_video(message: Message, state: FSMContext) -> None:
    data = await state.get_data()
    db.update_apk_field(data["apk_id"], "video_file_id", message.video.file_id)
    await state.clear()
    await message.answer("✅ Video yangilandi!", reply_markup=ADMIN_KEYBOARD)


@router.message(EditApkState.waiting_value, F.text)
async def edit_apk_text_field(message: Message, state: FSMContext) -> None:
    data = await state.get_data()
    db.update_apk_field(data["apk_id"], data["field"], message.text.strip())
    await state.clear()
    await message.answer("✅ Ma'lumot yangilandi!", reply_markup=ADMIN_KEYBOARD)


# ─── 🗑 APK o'chirish ─────────────────────────────────────────────────────────

@router.message(F.text == "🗑 APK o'chirish")
async def start_delete_apk(message: Message, state: FSMContext) -> None:
    if not admin_only(message):
        return
    apks = db.get_all_apks()
    if not apks:
        await message.answer("📭 Bazada APK mavjud emas.")
        return
    await state.set_state(DeleteApkState.select_apk)
    await message.answer("🗑 Qaysi APKni o'chirmoqchisiz?", reply_markup=apks_inline("delapk"))


@router.callback_query(DeleteApkState.select_apk, F.data.startswith("delapk:"))
async def delete_apk_selected(callback: CallbackQuery, state: FSMContext) -> None:
    apk_id = int(callback.data.split(":")[1])
    apk = db.get_apk_by_id(apk_id)
    await state.clear()
    await callback.message.edit_text(
        f"⚠️ <b>{apk['name']}</b> APKni o'chirishni tasdiqlaysizmi?",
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


@router.callback_query(F.data == "delcancel")
async def delete_cancelled(callback: CallbackQuery) -> None:
    await callback.message.edit_text("❌ O'chirish bekor qilindi.")
    await callback.answer()


# ─── 🎥 Video qo'shish ────────────────────────────────────────────────────────

@router.message(F.text == "🎥 Video qo'shish")
async def start_add_video(message: Message, state: FSMContext) -> None:
    if not admin_only(message):
        return
    apks = db.get_all_apks()
    if not apks:
        await message.answer("📭 Bazada APK mavjud emas.")
        return
    await state.set_state(AddVideoState.select_apk)
    await message.answer("📱 Qaysi APKga video qo'shmoqchisiz?", reply_markup=apks_inline("vidapk"))


@router.callback_query(AddVideoState.select_apk, F.data.startswith("vidapk:"))
async def video_apk_selected(callback: CallbackQuery, state: FSMContext) -> None:
    apk_id = int(callback.data.split(":")[1])
    await state.update_data(apk_id=apk_id)
    await state.set_state(AddVideoState.waiting_video)
    await callback.message.edit_text("🎥 Videoni yuboring:")
    await callback.answer()


@router.message(AddVideoState.waiting_video, F.video)
async def video_received(message: Message, state: FSMContext) -> None:
    data = await state.get_data()
    db.update_apk_field(data["apk_id"], "video_file_id", message.video.file_id)
    await state.clear()
    await message.answer("✅ Video muvaffaqiyatli qo'shildi!", reply_markup=ADMIN_KEYBOARD)


@router.message(AddVideoState.waiting_video)
async def video_wrong(message: Message) -> None:
    await message.answer("❌ Iltimos, video yuboring yoki /cancel bilan bekor qiling.")


# ─── 📝 Tavsif qo'shish ──────────────────────────────────────────────────────

@router.message(F.text == "📝 Tavsif qo'shish")
async def start_add_desc(message: Message, state: FSMContext) -> None:
    if not admin_only(message):
        return
    apks = db.get_all_apks()
    if not apks:
        await message.answer("📭 Bazada APK mavjud emas.")
        return
    await state.set_state(AddDescState.select_apk)
    await message.answer("📱 Qaysi APKga tavsif qo'shmoqchisiz?", reply_markup=apks_inline("descapk"))


@router.callback_query(AddDescState.select_apk, F.data.startswith("descapk:"))
async def desc_apk_selected(callback: CallbackQuery, state: FSMContext) -> None:
    apk_id = int(callback.data.split(":")[1])
    await state.update_data(apk_id=apk_id)
    await state.set_state(AddDescState.waiting_desc)
    await callback.message.edit_text("📝 Tavsifni kiriting:")
    await callback.answer()


@router.message(AddDescState.waiting_desc, F.text)
async def desc_received(message: Message, state: FSMContext) -> None:
    data = await state.get_data()
    db.update_apk_field(data["apk_id"], "description", message.text.strip())
    await state.clear()
    await message.answer("✅ Tavsif muvaffaqiyatli qo'shildi!", reply_markup=ADMIN_KEYBOARD)
