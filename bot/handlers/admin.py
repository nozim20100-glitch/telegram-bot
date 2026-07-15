from aiogram import Router, F
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import Message

from database import add_apk

ADMIN_ID = 8639222385

router = Router()


class AddApkState(StatesGroup):
    waiting_for_file = State()
    waiting_for_name = State()


def is_admin(message: Message) -> bool:
    return message.from_user is not None and message.from_user.id == ADMIN_ID


@router.message(Command("addapk"))
async def cmd_addapk(message: Message, state: FSMContext) -> None:
    if not is_admin(message):
        await message.answer("⛔ Sizda bu buyruqdan foydalanish huquqi yo'q.")
        return

    await state.set_state(AddApkState.waiting_for_file)
    await message.answer(
        "📂 Iltimos, APK faylini yuboring.\n\n"
        "Bekor qilish uchun /cancel yuboring."
    )


@router.message(AddApkState.waiting_for_file, F.document)
async def receive_apk_file(message: Message, state: FSMContext) -> None:
    doc = message.document
    if not doc.file_name or not doc.file_name.lower().endswith(".apk"):
        await message.answer("❌ Faqat .apk kengaytmali fayl yuboring.")
        return

    await state.update_data(file_id=doc.file_id)
    await state.set_state(AddApkState.waiting_for_name)
    await message.answer(
        "✅ Fayl qabul qilindi!\n\n"
        "📝 Endi bu APK uchun nom kiriting (masalan: MyApp v1.0):"
    )


@router.message(AddApkState.waiting_for_file)
async def wrong_file_type(message: Message) -> None:
    await message.answer("❌ Iltimos, .apk fayl yuboring yoki /cancel bilan bekor qiling.")


@router.message(AddApkState.waiting_for_name, F.text)
async def receive_apk_name(message: Message, state: FSMContext) -> None:
    name = message.text.strip()
    if not name:
        await message.answer("❌ Nom bo'sh bo'lishi mumkin emas. Qaytadan kiriting:")
        return

    data = await state.get_data()
    file_id = data.get("file_id")

    add_apk(name=name, file_id=file_id)
    await state.clear()

    await message.answer(
        f"✅ <b>{name}</b> APK muvaffaqiyatli bazaga saqlandi!\n\n"
        "Yangi APK qo'shish uchun /addapk buyrug'ini yuboring.",
        parse_mode="HTML",
    )


@router.message(Command("cancel"))
async def cmd_cancel(message: Message, state: FSMContext) -> None:
    current = await state.get_state()
    if current is None:
        await message.answer("Bekor qilish uchun hech narsa yo'q.")
        return
    await state.clear()
    await message.answer("❌ Amal bekor qilindi.")
