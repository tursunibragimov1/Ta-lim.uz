"""OWNER HOME (admin only): /admin, ow:* callbacks, user lookup, limits, blocks, service toggles."""
import os
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, KeyboardButton, ReplyKeyboardMarkup, Update
from telegram.ext import ContextTypes

from bot import config
from bot.keyboards import MAIN_MENU
from bot.storage.db import (
    count_active_today,
    count_blocked,
    count_new_today,
    count_users,
    daily_limit_default,
    find_user,
    get_setting,
    get_user,
    is_blocked,
    list_recent_users,
    log_action,
    recent_actions,
    recent_alerts,
    ref_bonus,
    service_on,
    set_setting,
    user_limit,
    user_refs,
)

WELCOME_TEXT = (
    "Assalomu alaykum! Ta-lim.uz ga xush kelibsiz. "
    "Pastdagi tugmalardan birini tanlang."
)

BERLIN = ZoneInfo("Europe/Berlin")

ADMIN_MENU = ReplyKeyboardMarkup(
    [
        [KeyboardButton("AI boshqaruv"), KeyboardButton("Xizmatlar")],
        [KeyboardButton("Sozlamalar"), KeyboardButton("Buyruqlar")],
        [KeyboardButton("Oddiy menyu")],
    ],
    resize_keyboard=True,
)

ADMIN_MENU_LABELS = [
    "AI boshqaruv",
    "Xizmatlar",
    "Sozlamalar",
    "Buyruqlar",
    "Oddiy menyu",
]


def is_admin(user_id) -> bool:
    return user_id in config.ADMIN_IDS


def _parse_ts(value):
    if value is None:
        return None
    if isinstance(value, datetime):
        moment = value
    else:
        try:
            moment = datetime.fromisoformat(str(value))
        except ValueError:
            return None
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=timezone.utc)
    return moment


def _fmt_dt(value, fmt="%d.%m %H:%M"):
    moment = _parse_ts(value)
    if moment is None:
        return "yo'q"
    return moment.astimezone(BERLIN).strftime(fmt)


def _fmt_time(value):
    return _fmt_dt(value, "%H:%M")


def _recent_lines(limit=5):
    rows = recent_actions(limit)
    if not rows:
        return "yo'q"
    return "\n".join(f"{_fmt_time(ts)} {action}" for ts, _actor_id, action in rows)


def _home_keyboard():
    return InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton("AI boshqaruv", callback_data="ow:ai"),
                InlineKeyboardButton("Xizmatlar", callback_data="ow:svc"),
            ],
            [
                InlineKeyboardButton("Sozlamalar", callback_data="ow:set"),
                InlineKeyboardButton("Oddiy menyu", callback_data="ow:menu"),
            ],
        ]
    )


def _back_keyboard(callback_data="ow:home"):
    return InlineKeyboardMarkup(
        [[InlineKeyboardButton("Orqaga", callback_data=callback_data)]]
    )


def owner_home_text(context=None) -> str:
    return (
        "OWNER HOME\n"
        "Holat: ishlayapti\n"
        f"Bugun faol: {count_active_today()}\n"
        f"Jami foydalanuvchi: {count_users()}\n"
        "Oxirgi amallar:\n"
        f"{_recent_lines(5)}"
    )


async def _edit_or_send(query, text, reply_markup=None):
    try:
        await query.edit_message_text(text, reply_markup=reply_markup)
    except Exception:
        await query.message.reply_text(text, reply_markup=reply_markup)


async def send_owner_home(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    text = owner_home_text(context)
    keyboard = _home_keyboard()
    if update.callback_query:
        await _edit_or_send(update.callback_query, text, keyboard)
    elif update.message:
        await update.message.reply_text(text, reply_markup=keyboard)


async def admin_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user = update.effective_user
    if user is None or not is_admin(user.id):
        if update.message:
            await update.message.reply_text(WELCOME_TEXT, reply_markup=MAIN_MENU)
        return
    set_setting(f"mode:{user.id}", "admin")
    log_action(user.id, "admin_open")
    if update.message:
        await update.message.reply_text("Admin paneli ochildi.", reply_markup=ADMIN_MENU)


def _ai_keyboard():
    return InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton("Tahlil", callback_data="ow:ai:tahlil"),
                InlineKeyboardButton("Avtopilot", callback_data="ow:ai:avto"),
            ],
            [InlineKeyboardButton("AI holati", callback_data="ow:ai:holat")],
            [InlineKeyboardButton("Orqaga", callback_data="ow:home")],
        ]
    )


def _ai_tahlil_text() -> str:
    off_count = sum(1 for name in config.SERVICES if not service_on(name))
    return (
        f"Yangi foydalanuvchilar (bugun): {count_new_today()}\n"
        f"Bugun faol: {count_active_today()}\n"
        f"Jami foydalanuvchi: {count_users()}\n"
        f"Bloklangan: {count_blocked()}\n"
        f"O'chirilgan xizmatlar: {off_count}"
    )


def _svc_keyboard():
    return InlineKeyboardMarkup(
        [
            [InlineKeyboardButton("Foydalanuvchini topish", callback_data="ow:svc:find")],
            [InlineKeyboardButton("Xizmatlar holati", callback_data="ow:svc:list")],
            [InlineKeyboardButton("Orqaga", callback_data="ow:home")],
        ]
    )


def _svc_list_keyboard():
    rows = []
    for index, name in enumerate(config.SERVICES):
        state = "yoqilgan" if service_on(name) else "o'chirilgan"
        rows.append(
            [InlineKeyboardButton(f"{name}: {state}", callback_data=f"ow:svc:t:{index}")]
        )
    rows.append([InlineKeyboardButton("Orqaga", callback_data="ow:svc")])
    return InlineKeyboardMarkup(rows)


def _svc_list_text() -> str:
    return (
        "Xizmatlar holati:\n"
        "O'chirilgan xizmat foydalanuvchiga "
        "'Bu xizmat vaqtincha o'chirilgan.' deb javob beradi."
    )


def _set_keyboard():
    return InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton("Foydalanuvchilar", callback_data="ow:set:users"),
                InlineKeyboardButton("Iqtisod", callback_data="ow:set:econ"),
            ],
            [
                InlineKeyboardButton("Tizim", callback_data="ow:set:sys"),
                InlineKeyboardButton("Xavfsizlik", callback_data="ow:set:sec"),
            ],
            [InlineKeyboardButton("Sinovlar", callback_data="ow:set:test")],
            [InlineKeyboardButton("Orqaga", callback_data="ow:home")],
        ]
    )


def _users_text() -> str:
    lines = [
        f"Jami foydalanuvchi: {count_users()}",
        f"Bugun faol: {count_active_today()}",
        f"Bloklangan: {count_blocked()}",
        "Oxirgi qo'shilganlar:",
    ]
    recent = list_recent_users(5)
    if not recent:
        lines.append("yo'q")
    else:
        for user in recent:
            name = user.get("full_name") or "yo'q"
            lines.append(f"{name} — {_fmt_dt(user.get('first_seen'), '%d.%m.%Y')}")
    return "\n".join(lines)


def _econ_text() -> str:
    return (
        f"Kunlik limit (standart): {daily_limit_default()}\n"
        f"Referal bonus: {ref_bonus()}\n"
        "Yangi qiymatlar keyingi so'rovlardan boshlab qo'llanadi."
    )


def _econ_keyboard():
    return InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton("Kunlik limit -5", callback_data="ow:econ:lim-"),
                InlineKeyboardButton("Kunlik limit +5", callback_data="ow:econ:lim+"),
            ],
            [
                InlineKeyboardButton("Referal -1", callback_data="ow:econ:ref-"),
                InlineKeyboardButton("Referal +1", callback_data="ow:econ:ref+"),
            ],
            [InlineKeyboardButton("Orqaga", callback_data="ow:set")],
        ]
    )


def _sys_text(context) -> str:
    started_at = context.bot_data.get("started_at") if context else None
    try:
        size_kb = os.path.getsize(config.DB_PATH) // 1024
        size_text = f"{size_kb} KB"
    except OSError:
        size_text = "noma'lum"
    return (
        "Bot ishlayapti\n"
        f"Ishga tushgan: {_fmt_dt(started_at)}\n"
        f"Baza hajmi: {size_text}\n"
        f"Adminlar soni: {len(config.ADMIN_IDS)}"
    )


def _sec_text() -> str:
    lines = [
        f"Bloklangan foydalanuvchilar: {count_blocked()}",
        "Oxirgi amallar:",
        _recent_lines(10),
        "Oxirgi ogohlantirishlar:",
    ]
    alerts = recent_alerts(10)
    if not alerts:
        lines.append("yo'q")
    else:
        for key, ts in alerts:
            lines.append(f"{_fmt_time(ts)} {key}")
    return "\n".join(lines)


def _test_keyboard():
    return InlineKeyboardMarkup(
        [
            [InlineKeyboardButton("Eslatma test", callback_data="ow:test:rem")],
            [InlineKeyboardButton("Test e'lon", callback_data="ow:test:ann")],
            [InlineKeyboardButton("Orqaga", callback_data="ow:set")],
        ]
    )


def _profile_text(user: dict) -> str:
    user_id = user["user_id"]
    full_name = user.get("full_name") or "yo'q"
    username = user.get("username") or "yo'q"
    status = "cheklangan" if is_blocked(user_id) else "faol"
    return (
        f"{full_name} (@{username})\n"
        f"Qo'shilgan: {_fmt_dt(user.get('first_seen'), '%d.%m.%Y')}\n"
        f"Oxirgi faollik: {_fmt_dt(user.get('last_active'))}\n"
        f"Bugungi limit: {user_limit(user_id)}\n"
        f"Referallar: {user_refs(user_id)}\n"
        f"Holat: {status}\n"
        f"ID: {user_id}"
    )


def _profile_keyboard(user_id: int):
    block_label = "Ochish" if is_blocked(user_id) else "Bloklash"
    return InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton("Limit +5", callback_data=f"ow:u:lim:{user_id}"),
                InlineKeyboardButton("Bonus +2", callback_data=f"ow:u:bon:{user_id}"),
            ],
            [
                InlineKeyboardButton(block_label, callback_data=f"ow:u:blk:{user_id}"),
                InlineKeyboardButton("Xabar yozish", callback_data=f"ow:u:msg:{user_id}"),
            ],
            [InlineKeyboardButton("Orqaga", callback_data="ow:svc")],
        ]
    )


async def _show_profile(query, user_id: int) -> None:
    user = get_user(user_id)
    if user is None:
        await _edit_or_send(query, "Topilmadi.", _svc_keyboard())
        return
    await _edit_or_send(query, _profile_text(user), _profile_keyboard(user_id))


async def owner_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    if query is None:
        return
    user = update.effective_user
    if user is None or not is_admin(user.id):
        await query.answer("Ruxsat yo'q.")
        return
    data = query.data or ""
    await query.answer()

    if data == "ow:home":
        log_action(user.id, "admin_open")
        await _edit_or_send(query, owner_home_text(context), _home_keyboard())
    elif data == "ow:ai":
        await _edit_or_send(query, "AI boshqaruv", _ai_keyboard())
    elif data == "ow:ai:tahlil":
        await _edit_or_send(query, _ai_tahlil_text(), _ai_keyboard())
    elif data == "ow:ai:avto":
        await _edit_or_send(
            query,
            "Avtopilot qoidalari AI ulangandan keyin qo'shiladi.",
            _ai_keyboard(),
        )
    elif data == "ow:ai:holat":
        await _edit_or_send(
            query,
            "AI: sozlanmagan. Gemini va Groq kalitlari ulangandan keyin shu yerda ko'rinadi.",
            _ai_keyboard(),
        )
    elif data == "ow:svc":
        await _edit_or_send(query, "Xizmatlar", _svc_keyboard())
    elif data == "ow:svc:find":
        context.user_data["awaiting_lookup"] = True
        await _edit_or_send(
            query,
            "Foydalanuvchi ID yoki @username yuboring. Bekor qilish: /cancel.",
            _svc_keyboard(),
        )
    elif data == "ow:svc:list":
        await _edit_or_send(query, _svc_list_text(), _svc_list_keyboard())
    elif data.startswith("ow:svc:t:"):
        try:
            index = int(data.split(":")[-1])
            name = config.SERVICES[index]
        except (ValueError, IndexError):
            return
        new_value = "off" if service_on(name) else "on"
        set_setting(f"svc:{name}", new_value)
        log_action(user.id, "Xizmat holati o'zgartirildi")
        await _edit_or_send(query, _svc_list_text(), _svc_list_keyboard())
    elif data.startswith("ow:u:"):
        parts = data.split(":")
        if len(parts) != 4:
            return
        action, target_raw = parts[2], parts[3]
        try:
            target_id = int(target_raw)
        except ValueError:
            return
        if action == "lim":
            set_setting(f"limit:{target_id}", user_limit(target_id) + 5)
            log_action(user.id, "Limit o'zgartirildi")
            await _show_profile(query, target_id)
        elif action == "bon":
            current = get_setting(f"bonus:{target_id}", "0")
            try:
                current_value = int(current)
            except (TypeError, ValueError):
                current_value = 0
            set_setting(f"bonus:{target_id}", current_value + 2)
            log_action(user.id, "Bonus berildi")
            await _show_profile(query, target_id)
        elif action == "blk":
            if is_blocked(target_id):
                set_setting(f"blocked:{target_id}", "0")
                log_action(user.id, "Blokdan chiqarildi")
            else:
                set_setting(f"blocked:{target_id}", "1")
                log_action(user.id, "Foydalanuvchi bloklandi")
            await _show_profile(query, target_id)
        elif action == "msg":
            context.user_data["reply_to"] = target_id
            await _edit_or_send(
                query,
                "Javobingizni yozing. Bekor qilish: /cancel.",
                _profile_keyboard(target_id),
            )
        else:
            return
    elif data == "ow:set":
        await _edit_or_send(query, "Sozlamalar", _set_keyboard())
    elif data == "ow:set:users":
        await _edit_or_send(query, _users_text(), _set_keyboard())
    elif data == "ow:set:econ":
        await _edit_or_send(query, _econ_text(), _econ_keyboard())
    elif data.startswith("ow:econ:"):
        action = data.split(":", 2)[-1]
        if action == "lim-":
            set_setting("daily_limit_default", max(5, daily_limit_default() - 5))
        elif action == "lim+":
            set_setting("daily_limit_default", min(50, daily_limit_default() + 5))
        elif action == "ref-":
            set_setting("ref_bonus", max(0, ref_bonus() - 1))
        elif action == "ref+":
            set_setting("ref_bonus", min(10, ref_bonus() + 1))
        else:
            return
        log_action(user.id, "Iqtisod o'zgartirildi")
        await _edit_or_send(query, _econ_text(), _econ_keyboard())
    elif data == "ow:set:sys":
        await _edit_or_send(query, _sys_text(context), _set_keyboard())
    elif data == "ow:set:sec":
        await _edit_or_send(query, _sec_text(), _set_keyboard())
    elif data == "ow:set:test":
        await _edit_or_send(query, "Sinovlar", _test_keyboard())
    elif data == "ow:test:rem":
        from bot.jobs import send_reminder

        await send_reminder(context.bot)
        await _edit_or_send(query, "Eslatma yuborildi.", _test_keyboard())
    elif data == "ow:test:ann":
        for admin_id in config.ADMIN_IDS:
            await context.bot.send_message(chat_id=admin_id, text="Test e'lon")
        await _edit_or_send(query, "Test e'lon adminlarga yuborildi.", _test_keyboard())
    elif data == "ow:menu":
        if query.message:
            await query.message.reply_text(WELCOME_TEXT, reply_markup=MAIN_MENU)


async def handle_admin_text(update: Update, context: ContextTypes.DEFAULT_TYPE) -> bool:
    """Handle admin-mode bottom keyboard texts. Returns True if handled."""
    user = update.effective_user
    if user is None or not is_admin(user.id):
        return False
    if not update.message or not update.message.text:
        return False
    text = update.message.text
    if text == "Oddiy menyu":
        set_setting(f"mode:{user.id}", "user")
        await update.message.reply_text(WELCOME_TEXT, reply_markup=MAIN_MENU)
        return True
    if text == "AI boshqaruv":
        await update.message.reply_text("AI boshqaruv", reply_markup=_ai_keyboard())
        return True
    if text == "Xizmatlar":
        await update.message.reply_text("Xizmatlar", reply_markup=_svc_keyboard())
        return True
    if text == "Sozlamalar":
        await update.message.reply_text("Sozlamalar", reply_markup=_set_keyboard())
        return True
    if text == "Buyruqlar":
        await update.message.reply_text(
            "Buyruqlar:\n"
            "/admin — admin paneli\n"
            "/start — boshlash\n"
            "/help — yordam\n"
            "/cancel — bekor qilish\n"
            "/reply <user_id> <matn> — foydalanuvchiga javob\n"
            "/eslatma_test — eslatma testi",
            reply_markup=ADMIN_MENU,
        )
        return True
    return False


async def handle_lookup(update: Update, context: ContextTypes.DEFAULT_TYPE) -> bool:
    """Handle admin text while awaiting_lookup. Returns True if handled."""
    if await handle_admin_text(update, context):
        return True
    if not context.user_data.get("awaiting_lookup"):
        return False
    user = update.effective_user
    if user is None or not is_admin(user.id):
        return False
    context.user_data.pop("awaiting_lookup", None)
    if not update.message or not update.message.text:
        return True
    found = find_user(update.message.text.strip())
    if found is None:
        await update.message.reply_text("Topilmadi.", reply_markup=_svc_keyboard())
        return True
    await update.message.reply_text(
        _profile_text(found), reply_markup=_profile_keyboard(found["user_id"])
    )
    return True


# Backwards-compatible names used by start.py / menu.py in earlier stages.
async def owner_label(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    return None


async def normal_mode(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user = update.effective_user
    if user is not None and is_admin(user.id):
        set_setting(f"mode:{user.id}", "user")
    if update.message:
        await update.message.reply_text(WELCOME_TEXT, reply_markup=MAIN_MENU)


admin_handler = admin_command
owner_home_handler = admin_command
