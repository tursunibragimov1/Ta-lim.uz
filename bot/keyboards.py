"""Bottom reply keyboards (MAIN_MENU, SECTION_MENUS), OWNER HOME (ADMIN_MENU)."""
from telegram import InlineKeyboardButton, InlineKeyboardMarkup, KeyboardButton, ReplyKeyboardMarkup

MAIN_MENU = ReplyKeyboardMarkup(
    [
        [KeyboardButton("AI Ustoz"), KeyboardButton("Mening ishlarim")],
        [KeyboardButton("Hujjat yaratish"), KeyboardButton("Profil")],
    ],
    resize_keyboard=True,
)

def _section_keyboard(labels):
    rows = [
        [KeyboardButton(labels[i]), KeyboardButton(labels[i + 1])]
        if i + 1 < len(labels)
        else [KeyboardButton(labels[i])]
        for i in range(0, len(labels), 2)
    ]
    rows.append([KeyboardButton("Orqaga")])
    return ReplyKeyboardMarkup(rows, resize_keyboard=True)


SECTION_MENUS = {
    "Mening ishlarim": _section_keyboard(
        ["Materiallar", "Konspekt va test", "Reja va eslatma"]
    ),
    "Hujjat yaratish": _section_keyboard(["Taqdimot matni", "Rezyume va ariza"]),
    "Profil": _section_keyboard(
        ["Limit", "Referal", "Qanday ishlaydi", "Adminga yozish"]
    ),
    "Reja va eslatma": _section_keyboard(
        ["Reja tuzish", "Eslatma qo'yish", "Eslatmalarim"]
    ),
}

OWNER_LABELS = [
    "AI COMMAND",
    "INTELLIGENCE",
    "USER UNIVERSE",
    "SERVICE STUDIO",
    "ECONOMY ENGINE",
    "AUTOPILOT",
    "SYSTEM CORE",
    "SECURITY CENTER",
    "EXPERIMENT LAB",
    "OWNER VAULT",
]

ADMIN_MENU = ReplyKeyboardMarkup(
    [
        [KeyboardButton(OWNER_LABELS[i]), KeyboardButton(OWNER_LABELS[i + 1])]
        for i in range(0, len(OWNER_LABELS), 2)
    ]
    + [[KeyboardButton("Oddiy rejim")]],
    resize_keyboard=True,
)

OWNER_BACK_KEYBOARD = InlineKeyboardMarkup(
    [[InlineKeyboardButton("Orqaga", callback_data="owner:home")]]
)
