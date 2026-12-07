import os
import logging

from aiogram import Router, F
from aiogram.filters import Command, CommandStart
from aiogram.types import Message, CallbackQuery
from aiogram.utils.keyboard import InlineKeyboardBuilder
from aiogram.exceptions import TelegramForbiddenError

from db import (
    save_user,
    is_premium,
    set_premium,
    add_premium_request,
    get_premium_request,
    set_request_status,
    add_signal,
    list_signals,
    list_users,
    count_users,
)

logger = logging.getLogger(__name__)
router = Router()


def get_admin_ids() -> set[int]:
    raw = os.getenv("ADMIN_IDS", "").strip()
    ids: set[int] = set()
    for part in raw.replace(";", ",").split(","):
        part = part.strip()
        if part.isdigit():
            ids.add(int(part))
    return ids


def is_admin(user_id: int) -> bool:
    return user_id in get_admin_ids()


def get_channel_id(env_name: str) -> int | None:
    raw = os.getenv(env_name, "").strip()
    if not raw:
        return None
    try:
        return int(raw)
    except ValueError:
        return None


def main_menu_keyboard() -> InlineKeyboardBuilder:
    kb = InlineKeyboardBuilder()
    kb.button(text="Free signals", callback_data="menu:free")
    kb.button(text="Premium", callback_data="menu:premium")
    kb.button(text="How it works", callback_data="menu:how")
    kb.button(text="Help", callback_data="menu:help")
    kb.adjust(1)
    return kb


def admin_keyboard() -> InlineKeyboardBuilder:
    kb = InlineKeyboardBuilder()
    kb.button(text="Send free signal", callback_data="admin:free")
    kb.button(text="Send premium signal", callback_data="admin:premium")
    kb.button(text="Stats", callback_data="admin:stats")
    kb.button(text="Broadcast help", callback_data="admin:broadcast_help")
    kb.adjust(1)
    return kb


async def send_main_menu(message: Message, label: str):
    await message.answer(
        f"{label}\n\nWhat would you like to do?",
        reply_markup=main_menu_keyboard(),
    )


@router.message(CommandStart())
async def cmd_start(message: Message):
    save_user(message.from_user.id, message.from_user.username, message.from_user.first_name)
    await send_main_menu(message, f"Welcome {message.from_user.first_name}, this is MeghaPips.")
    if is_admin(message.from_user.id):
        await message.answer("Admin mode is on. Use /admin for publishing tools.", reply_markup=admin_keyboard())


@router.message(Command("help"))
async def cmd_help(message: Message):
    save_user(message.from_user.id, message.from_user.username, message.from_user.first_name)
    text = (
        "MeghaPips commands\n"
        "/start - open the menu\n"
        "/free - how to get free signals\n"
        "/premium - premium info and request access\n"
        "/signals - latest signals saved by this bot\n"
        "/help - this list\n\n"
        "Admin:\n"
        "/admin - publishing panel\n"
        "/free_signal <text> - post to the free channel\n"
        "/premium_signal <text> - post to the premium channel\n"
        "/broadcast <text> - message all registered users\n"
        "/approve <request_id> - approve a premium request\n"
        "/reject <request_id> - reject a premium request\n"
        "/givepremium <user_id> - grant premium directly\n"
        "/revokepremium <user_id> - remove premium\n"
        "/stats - user and signal counts"
    )
    await message.answer(text, reply_markup=main_menu_keyboard())


@router.message(Command("free"))
async def cmd_free(message: Message):
    save_user(message.from_user.id, message.from_user.username, message.from_user.first_name)
    link = os.getenv("EXNESS_PARTNER_LINK", "").strip()
    if link:
        text = f"Free signals are for registered users. Open your account here: {link}\n\nThen come back and tap Free signals again."
    else:
        text = "Free signals are for registered users. The Exness partner link is not set yet. Please check back soon."
    await message.answer(text, reply_markup=main_menu_keyboard())


@router.message(Command("premium"))
async def cmd_premium(message: Message):
    save_user(message.from_user.id, message.from_user.username, message.from_user.first_name)
    if is_premium(message.from_user.id):
        await message.answer("You already have premium access. Use /signals to see the latest posts.", reply_markup=main_menu_keyboard())
        return
    kb = InlineKeyboardBuilder()
    kb.button(text="Request premium access", callback_data="premium:request")
    kb.button(text="Back", callback_data="menu:home")
    kb.adjust(1)
    whatsapp = os.getenv("WHATSAPP_LINK", "").strip()
    if whatsapp:
        kb.button(text="Chat on WhatsApp", url=whatsapp)
    text = "Premium gives you fuller signal posts. Tap request and the admin team will review it manually."
    await message.answer(text, reply_markup=kb)


@router.message(Command("signals"))
async def cmd_signals(message: Message):
    save_user(message.from_user.id, message.from_user.username, message.from_user.first_name)
    rows = list_signals(10)
    premium = is_premium(message.from_user.id)
    visible = [r for r in rows if r["kind"] == "free" or premium]
    if not visible:
        await message.answer("No signals posted yet. Check back soon.")
        return
    lines = []
    for row in visible:
        tag = "PREMIUM" if row["kind"] == "premium" else "FREE"
        lines.append(f"[{tag}] {row['text']}")
    await message.answer("\n\n".join(lines))


@router.message(Command("admin"))
async def cmd_admin(message: Message):
    if not is_admin(message.from_user.id):
        await message.answer("Admins only.")
        return
    await message.answer("MeghaPips admin panel", reply_markup=admin_keyboard())


@router.message(Command("free_signal"))
async def cmd_free_signal(message: Message):
    if not is_admin(message.from_user.id):
        await message.answer("Admins only.")
        return
    parts = message.text.split(None, 1)
    if len(parts) < 2 or not parts[1].strip():
        await message.answer("Use: /free_signal <text>")
        return
    text = parts[1].strip()
    channel_id = get_channel_id("FREE_CHANNEL_ID")
    if channel_id is None:
        await message.answer("FREE_CHANNEL_ID is not set. Add it to .env first.")
        return
    try:
        await message.bot.send_message(channel_id, f"FREE SIGNAL\n\n{text}")
    except Exception as exc:
        logger.exception("free signal send failed")
        await message.answer(f"Could not post to the free channel: {exc}")
        return
    add_signal("free", text)
    await message.answer("Free signal posted.")


@router.message(Command("premium_signal"))
async def cmd_premium_signal(message: Message):
    if not is_admin(message.from_user.id):
        await message.answer("Admins only.")
        return
    parts = message.text.split(None, 1)
    if len(parts) < 2 or not parts[1].strip():
        await message.answer("Use: /premium_signal <text>")
        return
    text = parts[1].strip()
    channel_id = get_channel_id("PREMIUM_CHANNEL_ID")
    if channel_id is None:
        await message.answer("PREMIUM_CHANNEL_ID is not set. Add it to .env first.")
        return
    try:
        await message.bot.send_message(channel_id, f"PREMIUM SIGNAL\n\n{text}")
    except Exception as exc:
        logger.exception("premium signal send failed")
        await message.answer(f"Could not post to the premium channel: {exc}")
        return
    add_signal("premium", text)
    await message.answer("Premium signal posted.")


@router.message(Command("broadcast"))
async def cmd_broadcast(message: Message):
    if not is_admin(message.from_user.id):
        await message.answer("Admins only.")
        return
    parts = message.text.split(None, 1)
    if len(parts) < 2 or not parts[1].strip():
        await message.answer("Use: /broadcast <text>")
        return
    import asyncio

    text = parts[1].strip()
    users = list_users()
    ok = 0
    failed = 0
    for row in users:
        try:
            await message.bot.send_message(row["user_id"], text)
            ok += 1
        except TelegramForbiddenError:
            failed += 1
        except Exception:
            failed += 1
        await asyncio.sleep(0.05)
    await message.answer(f"Broadcast done. Sent: {ok}. Failed: {failed}.")


@router.message(Command("approve"))
async def cmd_approve(message: Message):
    if not is_admin(message.from_user.id):
        await message.answer("Admins only.")
        return
    parts = message.text.split()
    if len(parts) != 2 or not parts[1].isdigit():
        await message.answer("Use: /approve <request_id>")
        return
    request_id = int(parts[1])
    req = get_premium_request(request_id)
    if req is None:
        await message.answer("Request not found.")
        return
    if req["status"] != "pending":
        await message.answer(f"Request is already {req['status']}.")
        return
    set_premium(req["user_id"], True)
    set_request_status(request_id, "approved")
    try:
        await message.bot.send_message(req["user_id"], "Your premium access was approved. Welcome to MeghaPips premium.")
    except Exception:
        logger.exception("approve notify failed")
    await message.answer(f"Approved request {request_id}.")


@router.message(Command("reject"))
async def cmd_reject(message: Message):
    if not is_admin(message.from_user.id):
        await message.answer("Admins only.")
        return
    parts = message.text.split()
    if len(parts) != 2 or not parts[1].isdigit():
        await message.answer("Use: /reject <request_id>")
        return
    request_id = int(parts[1])
    req = get_premium_request(request_id)
    if req is None:
        await message.answer("Request not found.")
        return
    if req["status"] != "pending":
        await message.answer(f"Request is already {req['status']}.")
        return
    set_request_status(request_id, "rejected")
    try:
        await message.bot.send_message(req["user_id"], "Your premium request was not approved. You can request again later.")
    except Exception:
        logger.exception("reject notify failed")
    await message.answer(f"Rejected request {request_id}.")


@router.message(Command("givepremium"))
async def cmd_givepremium(message: Message):
    if not is_admin(message.from_user.id):
        await message.answer("Admins only.")
        return
    parts = message.text.split()
    if len(parts) != 2 or not parts[1].isdigit():
        await message.answer("Use: /givepremium <user_id>")
        return
    user_id = int(parts[1])
    set_premium(user_id, True)
    await message.answer(f"Premium granted to {user_id}.")


@router.message(Command("revokepremium"))
async def cmd_revokepremium(message: Message):
    if not is_admin(message.from_user.id):
        await message.answer("Admins only.")
        return
    parts = message.text.split()
    if len(parts) != 2 or not parts[1].isdigit():
        await message.answer("Use: /revokepremium <user_id>")
        return
    user_id = int(parts[1])
    set_premium(user_id, False)
    await message.answer(f"Premium removed from {user_id}.")


@router.message(Command("stats"))
async def cmd_stats(message: Message):
    if not is_admin(message.from_user.id):
        await message.answer("Admins only.")
        return
    await message.answer(f"Registered users: {count_users()}")


@router.callback_query(F.data.startswith("menu:"))
async def cb_menu(callback: CallbackQuery):
    await callback.answer()
    action = callback.data.split(":", 1)[1]
    if action == "home":
        await callback.message.answer("MeghaPips menu", reply_markup=main_menu_keyboard())
    elif action == "free":
        link = os.getenv("EXNESS_PARTNER_LINK", "").strip()
        if link:
            kb = InlineKeyboardBuilder()
            kb.button(text="Open Exness registration", url=link)
            kb.button(text="Back", callback_data="menu:home")
            kb.adjust(1)
            await callback.message.answer("Tap below to register, then come back for free signals.", reply_markup=kb)
        else:
            await callback.message.answer("The Exness partner link is not set yet. Please check back soon.")
    elif action == "premium":
        kb = InlineKeyboardBuilder()
        kb.button(text="Premium info", callback_data="menu:premium_info")
        kb.button(text="Back", callback_data="menu:home")
        kb.adjust(1)
        await callback.message.answer("Premium is for members who want fuller signal posts. Request access from /premium.", reply_markup=kb)
    elif action == "premium_info":
        await callback.message.answer("Premium requests are reviewed manually by the admin team. Tap /premium to request access.")
    elif action == "how":
        await callback.message.answer("1. Register with the partner link for free signals.\n2. Request premium if you want more.\n3. The admin team reviews premium requests by hand.")
    elif action == "help":
        await callback.message.answer("Commands: /start /free /premium /signals /help")


@router.callback_query(F.data == "premium:request")
async def cb_premium_request(callback: CallbackQuery):
    await callback.answer()
    if is_premium(callback.from_user.id):
        await callback.message.answer("You already have premium access.")
        return
    request_id = add_premium_request(callback.from_user.id)
    await callback.message.answer(f"Request sent. Keep this ID: {request_id}. The admin team will review it.")
    for admin_id in get_admin_ids():
        try:
            await callback.bot.send_message(
                admin_id,
                f"New premium request {request_id} from user {callback.from_user.id}. Approve with /approve {request_id}",
            )
        except Exception:
            logger.exception("admin notify failed")


@router.callback_query(F.data.startswith("admin:"))
async def cb_admin(callback: CallbackQuery):
    await callback.answer()
    if not is_admin(callback.from_user.id):
        await callback.message.answer("Admins only.")
        return
    action = callback.data.split(":", 1)[1]
    if action == "free":
        await callback.message.answer("Use: /free_signal <text>")
    elif action == "premium":
        await callback.message.answer("Use: /premium_signal <text>")
    elif action == "stats":
        await callback.message.answer(f"Registered users: {count_users()}")
    elif action == "broadcast_help":
        await callback.message.answer("Use: /broadcast <text> to message all registered users.")
