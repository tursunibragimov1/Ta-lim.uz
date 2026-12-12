"""Bottom reply keyboard (MAIN_MENU) and inline sub-menus (SUB_MENUS)."""
from telegram import InlineKeyboardButton, InlineKeyboardMarkup, KeyboardButton, ReplyKeyboardMarkup

MAIN_MENU = ReplyKeyboardMarkup(
    [
        [KeyboardButton("AI Ustoz"), KeyboardButton("Mening ishlarim")],
        [KeyboardButton("Hujjat yaratish"), KeyboardButton("Profil")],
    ],
    resize_keyboard=True,
)

SUB_MENUS = {
    "AI Ustoz": InlineKeyboardMarkup([]),
    "Mening ishlarim": InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton("Materiallar", callback_data="Materiallar"),
                InlineKeyboardButton("Konspekt va test", callback_data="Konspekt va test"),
            ],
            [
                InlineKeyboardButton("Reja tuzish", callback_data="Reja tuzish"),
            ],
        ]
    ),
    "Hujjat yaratish": InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton("Taqdimot matni", callback_data="Taqdimot matni"),
                InlineKeyboardButton("Rezyume va ariza", callback_data="Rezyume va ariza"),
            ],
        ]
    ),
    "Profil": InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton("Limit", callback_data="Limit"),
                InlineKeyboardButton("Referal", callback_data="Referal"),
            ],
            [
                InlineKeyboardButton("Qanday ishlaydi", callback_data="Qanday ishlaydi"),
                InlineKeyboardButton("Adminga yozish", callback_data="Adminga yozish"),
            ],
        ]
    ),
}
