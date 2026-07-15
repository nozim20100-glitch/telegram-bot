from aiogram.types import (
    ReplyKeyboardMarkup,
    KeyboardButton,
    InlineKeyboardMarkup,
    InlineKeyboardButton,
)
from database import get_all_apks, get_all_categories

ADMIN_ID = 8639222385


def main_keyboard(user_id: int) -> ReplyKeyboardMarkup:
    rows = [[KeyboardButton(text="📱 APKlar")]]
    return ReplyKeyboardMarkup(keyboard=rows, resize_keyboard=True)


ADMIN_PANEL_KB = InlineKeyboardMarkup(inline_keyboard=[
    [
        InlineKeyboardButton(text="➕ APK qo'shish",    callback_data="ap:addapk"),
        InlineKeyboardButton(text="📂 Kategoriya",       callback_data="ap:addcat"),
    ],
    [
        InlineKeyboardButton(text="✏️ Tahrirlash",       callback_data="ap:edit"),
        InlineKeyboardButton(text="🗑 O'chirish",        callback_data="ap:delete"),
    ],
    [
        InlineKeyboardButton(text="🎥 Video qo'shish",   callback_data="ap:video"),
        InlineKeyboardButton(text="📝 Tavsif qo'shish",  callback_data="ap:desc"),
    ],
])


def categories_inline(prefix: str = "cat") -> InlineKeyboardMarkup:
    cats = get_all_categories()
    buttons = [
        [InlineKeyboardButton(text=c["name"], callback_data=f"{prefix}:{c['id']}")]
        for c in cats
    ]
    buttons.append([InlineKeyboardButton(text="❌ Bekor", callback_data="ap:cancel")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def apks_inline(prefix: str) -> InlineKeyboardMarkup:
    apks = get_all_apks()
    buttons = [
        [InlineKeyboardButton(
            text=f"{a['name']}" + (f"  [{a['category_name']}]" if a['category_name'] else ""),
            callback_data=f"{prefix}:{a['id']}"
        )]
        for a in apks
    ]
    buttons.append([InlineKeyboardButton(text="❌ Bekor", callback_data="ap:cancel")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def apk_edit_fields_inline(apk_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="📝 Nom",        callback_data=f"ef:{apk_id}:name"),
            InlineKeyboardButton(text="📄 Tavsif",     callback_data=f"ef:{apk_id}:description"),
        ],
        [
            InlineKeyboardButton(text="🎥 Video",      callback_data=f"ef:{apk_id}:video_file_id"),
            InlineKeyboardButton(text="📦 APK fayl",   callback_data=f"ef:{apk_id}:file_id"),
        ],
        [
            InlineKeyboardButton(text="📂 Kategoriya", callback_data=f"ef:{apk_id}:category_id"),
            InlineKeyboardButton(text="❌ Bekor",       callback_data="ap:cancel"),
        ],
    ])


def confirm_delete_inline(apk_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[[
        InlineKeyboardButton(text="✅ Ha, o'chir", callback_data=f"delconfirm:{apk_id}"),
        InlineKeyboardButton(text="❌ Yo'q",       callback_data="ap:cancel"),
    ]])
