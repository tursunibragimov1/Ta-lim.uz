"""Bottom reply keyboard (MAIN_MENU)."""
from telegram import InlineKeyboardButton, InlineKeyboardMarkup, KeyboardButton, ReplyKeyboardMarkup

MAIN_MENU = ReplyKeyboardMarkup(
    [
        [KeyboardButton("AI Ustoz"), KeyboardButton("Mening materialim")],
        [KeyboardButton("Rasm va ovoz"), KeyboardButton("Reja va eslatma")],
        [KeyboardButton("Taqdimot matni"), KeyboardButton("Rezyume va ariza")],
        [KeyboardButton("Referal"), KeyboardButton("Profil")],
    ],
    resize_keyboard=True,
)

SUB_MENUS = {
    "Profil": InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton("Kunlik limit", callback_data="Kunlik limit"),
                InlineKeyboardButton("Qanday ishlaydi", callback_data="Qanday ishlaydi"),
            ],
            [
                InlineKeyboardButton("Mening ma'lumotlarim", callback_data="Mening ma'lumotlarim"),
                InlineKeyboardButton("Adminga yozish", callback_data="Adminga yozish"),
            ],
        ]
    ),
}
