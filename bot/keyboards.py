"""Bottom reply keyboard (MAIN_MENU), inline sub-menus (SUB_MENUS), OWNER HOME (ADMIN_MENU)."""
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
