"""Bottom reply keyboard (MAIN_MENU)."""
from telegram import KeyboardButton, ReplyKeyboardMarkup

MAIN_MENU = ReplyKeyboardMarkup(
    [
        [KeyboardButton("AI Ustoz"), KeyboardButton("Mening materialim")],
        [KeyboardButton("Rasm va ovoz"), KeyboardButton("Reja va eslatma")],
        [KeyboardButton("Taqdimot matni"), KeyboardButton("Rezyume va ariza")],
        [KeyboardButton("Referal"), KeyboardButton("Profil")],
    ],
    resize_keyboard=True,
)
