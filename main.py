import html
import logging
import os
import re
import secrets
import time
from contextlib import asynccontextmanager
from typing import Optional

from fastapi import FastAPI, Request, Response
from telegram import ChatMember, LinkPreviewOptions, Message, Update, User
from telegram.constants import ChatMemberStatus, ChatType, ParseMode
from telegram.error import TelegramError
from telegram.ext import (
    Application,
    ChatMemberHandler,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters,
)

from games import games_command, is_games_trigger, register_game_handlers

logging.basicConfig(
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    level=logging.INFO,
)
# Prevent httpx INFO logs from printing the Telegram bot token in request URLs.
logging.getLogger("httpx").setLevel(logging.WARNING)
logger = logging.getLogger("3aldjia")

WELCOME_TEXT = (
    "أهلاً بك عند علجية 👓⚡️ (المسؤولة الإدارية الصارمة لـ New Era).\n"
    "<blockquote>هنا ماكانش التمسخير وماكانش التأخير!\n"
    "• كلش يمشي بالنظام وبالمسطرة 📏\n"
    "• اللي يخدم نيشان نعاونوه، واللي يكثر الهدرة... يعرف واش يستناه 👀</blockquote>\n"
    "اضغط على Start وبدا تخدم على روحك بلا ما تضيعلي وقتي!"
)

RULES_BLOCK = (
    "<blockquote><b>📜 قوانين المجموعة:</b>\n"
    "1️⃣ السب ممنوع منعاً باتاً.\n"
    "2️⃣ أي قلة احترام ممنوعة بجميع أنواعها.\n"
    "3️⃣ أي ذكر لأي أستاذ جامعي أو أحد أفراد الطاقم الجامعي بأي قلة احترام محرّم تحريماً تاماً.\n"
    "4️⃣ إرسال أي روابط ممنوع.</blockquote>"
)

RULES_TEXT = (
    "👓⚡️ <b>قوانين مجموعة New Era</b> (تحت إشراف علجية):\n"
    f"{RULES_BLOCK}\n"
    "كلش يمشي بالنظام وبالمسطرة 📏 — الالتزام واجب على الجميع!"
)

GROUP_WELCOME_TEMPLATE = (
    "أهلاً بك {mention} في New Era 👓⚡️ (مع علجية المسؤولة الإدارية الصارمة).\n"
    "هنا ماكانش التمسخير وماكانش التأخير! كلش يمشي بالنظام وبالمسطرة 📏\n"
    f"{RULES_BLOCK}\n"
    "التزم بالقوانين وبدا تخدم على روحك بلا ما تضيعلي وقتي!"
)

BOT_CALL_REPLY_TEXT = (
    "نعم، أنا <b>علجية</b> 👓⚡️ (البوت الإداري الصارم لـ New Era).\n"
    "<blockquote>هنا كلش يمشي بالنظام وبالمسطرة 📏\n"
    "يرجى احترام قوانين المجموعة وعدم إرسال روابط مشبوهة مثل "
    "<code>t.me/medsparkouargula</code>.\n"
    "• أي مخالفة تساوي حذف فوري وتحذير، وعند 3 تحذيرات = حظر مباشر 🚫</blockquote>\n"
    "اللي يخدم نيشان مرحبا بيه، وبلا ما تضيعولي وقتي! 👀"
)

RULES_TRIGGER_PATTERN = re.compile(r"(?<!\w)(?:ال)?قوانين(?!\w)")

CALL_BOT_PATTERN = re.compile(
    r"(?<![\w@])(?:@rabbatelbaytbot|3aldjia|علجي[ةه])(?!\w)",
    re.IGNORECASE,
)

BLOCKED_LINK_PATTERN = re.compile(
    r"(?<![a-z0-9_.-])(?:https?://)?(?:www\.)?"
    r"(?:(?:t\.me|telegram\.me|telegram\.dog)/medsparkouargula(?![a-z0-9_])(?:/[^\s]*)?"
    r"|(?:[a-z0-9-]+\.)*medspark\.online(?![a-z0-9-])(?:/[^\s]*)?)",
    re.IGNORECASE,
)

MAX_WARNINGS = 3
WELCOME_DEDUP_SECONDS = 30.0

# In-memory warning tracker: {chat_id: {offender_key: count}}
warnings_store: dict[str, dict[str, int]] = {}

# In-memory offender metadata: {chat_id: {offender_key: {"id", "name", "username", "is_channel"}}}
offenders_meta: dict[str, dict[str, dict[str, object]]] = {}

# In-memory banned list per chat: {chat_id: {offender_key: {"id", "name", "username", "is_channel"}}}
banned_store: dict[str, dict[str, dict[str, object]]] = {}

# Deduplicate rapid chat_member + NEW_CHAT_MEMBERS events: {(chat_id, user_id): monotonic_ts}
recent_welcomes: dict[tuple[int, int], float] = {}


def load_config() -> tuple[str, str, str]:
    bot_token = os.environ.get("BOT_TOKEN", "").strip()
    webhook_url = os.environ.get("WEBHOOK_URL", "").strip().rstrip("/")
    webhook_secret = os.getenv("WEBHOOK_SECRET", "3aldjia_secret_path").strip()

    if not bot_token:
        raise RuntimeError("Missing required environment variable: BOT_TOKEN")
    if not webhook_url:
        raise RuntimeError("Missing required environment variable: WEBHOOK_URL")
    if not webhook_secret:
        raise RuntimeError("Environment variable WEBHOOK_SECRET must not be empty")
    if not webhook_url.startswith("https://"):
        logger.warning(
            "WEBHOOK_URL does not start with https://; Telegram webhooks require HTTPS."
        )

    return bot_token, webhook_url, webhook_secret


def contains_blocked_link(message: Message) -> bool:
    """Return True if message text, caption, or embedded link entities match a blocked URL."""
    text = message.text or message.caption or ""
    if text and BLOCKED_LINK_PATTERN.search(text):
        return True

    entities = tuple(message.entities or ()) + tuple(message.caption_entities or ())
    for entity in entities:
        if entity.url and BLOCKED_LINK_PATTERN.search(entity.url):
            return True

    return False


def is_asking_rules(message: Message) -> bool:
    """Return True if message asks for قوانين / القوانين."""
    text = message.text or message.caption or ""
    return bool(text and RULES_TRIGGER_PATTERN.search(text))


def is_calling_bot(message: Message) -> bool:
    """Return True if message mentions @RabbatElBaytBot or calls 3aldjia / علجية."""
    text = message.text or message.caption or ""
    return bool(text and CALL_BOT_PATTERN.search(text))


async def is_admin_or_anonymous(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> bool:
    message = update.effective_message
    chat = update.effective_chat
    user = update.effective_user

    if not chat or chat.type not in (ChatType.GROUP, ChatType.SUPERGROUP):
        return False

    # Anonymous group admin posting on behalf of the group itself.
    if message and message.sender_chat and message.sender_chat.id == chat.id:
        return True

    # Automatic forwards from a linked channel should not be moderated.
    if message and message.is_automatic_forward:
        return True

    if not user:
        return True

    try:
        member = await context.bot.get_chat_member(chat.id, user.id)
    except TelegramError as exc:
        logger.warning(
            "Failed to check admin status for user %s in chat %s: %s",
            user.id,
            chat.id,
            exc,
        )
        return False

    return member.status in (ChatMemberStatus.ADMINISTRATOR, ChatMemberStatus.OWNER)


async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.effective_message:
        return

    try:
        await update.effective_message.reply_text(
            WELCOME_TEXT,
            parse_mode=ParseMode.HTML,
        )
    except TelegramError as exc:
        logger.warning("Failed to send /start welcome message: %s", exc)


def _is_active_member(member: ChatMember) -> bool:
    if member.status in (
        ChatMemberStatus.MEMBER,
        ChatMemberStatus.OWNER,
        ChatMemberStatus.ADMINISTRATOR,
    ):
        return True
    if member.status == ChatMemberStatus.RESTRICTED:
        return bool(getattr(member, "is_member", False))
    return False


def should_send_welcome(chat_id: int, user_id: int) -> bool:
    now = time.monotonic()
    stale_keys = [
        key for key, ts in recent_welcomes.items() if now - ts > WELCOME_DEDUP_SECONDS
    ]
    for key in stale_keys:
        recent_welcomes.pop(key, None)

    key = (chat_id, user_id)
    if key in recent_welcomes:
        return False
    recent_welcomes[key] = now
    return True


async def send_group_welcome(
    chat_id: int,
    user: User,
    context: ContextTypes.DEFAULT_TYPE,
    thread_id: Optional[int] = None,
) -> None:
    if user.is_bot or not should_send_welcome(chat_id, user.id):
        return

    safe_name = html.escape(user.first_name or "عضو جديد")
    mention = f'<a href="tg://user?id={user.id}">{safe_name}</a>'
    text = GROUP_WELCOME_TEMPLATE.format(mention=mention)

    try:
        await context.bot.send_message(
            chat_id=chat_id,
            text=text,
            parse_mode=ParseMode.HTML,
            message_thread_id=thread_id,
        )
        logger.info("Welcomed new member %s in chat %s.", user.id, chat_id)
    except TelegramError as exc:
        logger.warning(
            "Failed to send welcome message for user %s in chat %s: %s",
            user.id,
            chat_id,
            exc,
        )


async def welcome_on_chat_member(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> None:
    chat_member = update.chat_member
    if not chat_member:
        return

    chat = chat_member.chat
    if chat.type not in (ChatType.GROUP, ChatType.SUPERGROUP):
        return

    was_member = _is_active_member(chat_member.old_chat_member)
    is_member = _is_active_member(chat_member.new_chat_member)

    # Keep banned_store in sync if an admin unbans a user via Telegram UI.
    if (
        chat_member.old_chat_member.status == ChatMemberStatus.BANNED
        and chat_member.new_chat_member.status != ChatMemberStatus.BANNED
    ):
        chat_banned = banned_store.get(str(chat.id))
        if chat_banned:
            chat_banned.pop(str(chat_member.new_chat_member.user.id), None)

    if not was_member and is_member:
        await send_group_welcome(chat.id, chat_member.new_chat_member.user, context)


async def welcome_on_new_members(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> None:
    message = update.effective_message
    chat = update.effective_chat
    if (
        not message
        or not chat
        or chat.type not in (ChatType.GROUP, ChatType.SUPERGROUP)
        or not message.new_chat_members
    ):
        return

    thread_id = message.message_thread_id if message.is_topic_message else None
    for new_member in message.new_chat_members:
        await send_group_welcome(chat.id, new_member, context, thread_id=thread_id)


async def rules_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.effective_message:
        return

    try:
        await update.effective_message.reply_text(
            RULES_TEXT,
            parse_mode=ParseMode.HTML,
        )
    except TelegramError as exc:
        logger.warning("Failed to send /rules message: %s", exc)


async def moderate_message(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    message = update.effective_message
    chat = update.effective_chat
    user = update.effective_user

    if not message or not chat:
        return

    # 1. Link moderation in groups & supergroups takes priority over replies.
    if chat.type in (ChatType.GROUP, ChatType.SUPERGROUP) and contains_blocked_link(
        message
    ):
        if not await is_admin_or_anonymous(update, context):
            await _enforce_link_moderation(update, context)
            return

    # 2. Ignore edits for keyword replies so we don't double-reply.
    if not update.message:
        return

    # 3. Launch games menu when someone says ألعاب / العاب.
    if is_games_trigger(update.message):
        await games_command(update, context)
        return

    # 4. Reply with group rules when someone says قوانين / القوانين.
    if is_asking_rules(update.message):
        try:
            await update.message.reply_text(
                RULES_TEXT,
                parse_mode=ParseMode.HTML,
            )
            logger.info("Sent group rules in chat %s.", chat.id)
        except TelegramError as exc:
            logger.warning("Failed to send rules in chat %s: %s", chat.id, exc)
        return

    # 5. Reply when someone calls 3aldjia.
    if is_calling_bot(update.message):
        try:
            await update.message.reply_text(
                BOT_CALL_REPLY_TEXT,
                parse_mode=ParseMode.HTML,
                link_preview_options=LinkPreviewOptions(is_disabled=True),
            )
            logger.info("Replied to bot mention in chat %s.", chat.id)
        except TelegramError as exc:
            logger.warning(
                "Failed to reply to bot mention in chat %s: %s",
                chat.id,
                exc,
            )


async def _enforce_link_moderation(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> None:
    message = update.effective_message
    chat = update.effective_chat
    user = update.effective_user

    if not message or not chat:
        return

    try:
        await message.delete()
    except TelegramError as exc:
        logger.warning(
            "Failed to delete offending message %s in chat %s: %s",
            message.message_id,
            chat.id,
            exc,
        )

    chat_key = str(chat.id)
    sender_chat = message.sender_chat
    is_channel_sender = bool(sender_chat and sender_chat.id != chat.id)

    if is_channel_sender and sender_chat:
        offender_key = f"channel:{sender_chat.id}"
        offender_name = sender_chat.title or "القناة"
        offender_username = (sender_chat.username or "").lower()
        mention = html.escape(offender_name)
        meta: dict[str, object] = {
            "id": sender_chat.id,
            "name": offender_name,
            "username": offender_username,
            "is_channel": True,
        }
    elif user:
        offender_key = str(user.id)
        offender_name = user.first_name or "مستخدم"
        offender_username = (user.username or "").lower()
        safe_name = html.escape(offender_name)
        mention = f'<a href="tg://user?id={user.id}">{safe_name}</a>'
        meta = {
            "id": user.id,
            "name": offender_name,
            "username": offender_username,
            "is_channel": False,
        }
    else:
        return

    offenders_meta.setdefault(chat_key, {})[offender_key] = meta

    chat_warnings = warnings_store.setdefault(chat_key, {})
    current_warns = chat_warnings.get(offender_key, 0) + 1
    chat_warnings[offender_key] = current_warns

    thread_id = message.message_thread_id if message.is_topic_message else None

    if current_warns >= MAX_WARNINGS:
        try:
            if is_channel_sender and sender_chat:
                await context.bot.ban_chat_sender_chat(
                    chat_id=chat.id,
                    sender_chat_id=sender_chat.id,
                )
            elif user:
                await context.bot.ban_chat_member(
                    chat_id=chat.id,
                    user_id=user.id,
                )
        except TelegramError as exc:
            logger.warning(
                "Failed to ban %s in chat %s: %s",
                offender_key,
                chat.id,
                exc,
            )

        chat_warnings.pop(offender_key, None)
        banned_store.setdefault(chat_key, {})[offender_key] = meta

        notice_text = (
            f"🚫 تم حظر {mention} ({MAX_WARNINGS}/{MAX_WARNINGS}).\n"
            f"السبب: إرسال {MAX_WARNINGS} روابط مشبوهة.\n"
            "نتمنى لكم رحلة ممتعة"
        )
        logger.info(
            "Banned %s in chat %s after reaching %s warnings.",
            offender_key,
            chat.id,
            MAX_WARNINGS,
        )
    else:
        notice_text = (
            f"⚠️ تحذير لـ {mention} ({current_warns}/{MAX_WARNINGS}).\n"
            "السبب: إرسال روابط مشبوهة."
        )
        logger.info(
            "Warned %s in chat %s (%s/%s).",
            offender_key,
            chat.id,
            current_warns,
            MAX_WARNINGS,
        )

    try:
        await context.bot.send_message(
            chat_id=chat.id,
            text=notice_text,
            parse_mode=ParseMode.HTML,
            message_thread_id=thread_id,
        )
    except TelegramError as exc:
        logger.warning(
            "Failed to send moderation notice in chat %s: %s",
            chat.id,
            exc,
        )


def _format_offender_mention(
    offender_key: str, meta: Optional[dict[str, object]] = None
) -> str:
    if meta:
        name = html.escape(str(meta.get("name") or offender_key))
        if meta.get("is_channel"):
            return name
        target_id = meta.get("id", offender_key)
        return f'<a href="tg://user?id={target_id}">{name}</a>'

    if offender_key.startswith("channel:"):
        return f"<code>{html.escape(offender_key)}</code>"
    return f'<a href="tg://user?id={html.escape(offender_key)}">{html.escape(offender_key)}</a>'


async def _require_group_admin(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> bool:
    message = update.effective_message
    chat = update.effective_chat
    if not message or not chat:
        return False

    if chat.type not in (ChatType.GROUP, ChatType.SUPERGROUP):
        try:
            await message.reply_text("ℹ️ استخدم هذا الأمر داخل المجموعة.")
        except TelegramError:
            pass
        return False

    if not await is_admin_or_anonymous(update, context):
        try:
            await message.reply_text("⛔ هذه الأوامر للمشرفين فقط!")
        except TelegramError:
            pass
        return False

    return True


def _resolve_target(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
    chat_key: str,
) -> Optional[tuple[str, int, bool, Optional[dict[str, object]]]]:
    """Resolve target offender from command args (ID / @username) or replied message."""
    message = update.effective_message
    chat = update.effective_chat
    chat_meta = offenders_meta.get(chat_key, {})
    chat_banned = banned_store.get(chat_key, {})

    args = getattr(context, "args", None) or []
    if args:
        raw = args[0].strip()
        if raw.startswith("@"):
            needle = raw[1:].lower()
            for store in (chat_meta, chat_banned):
                for key, info in store.items():
                    if str(info.get("username") or "").lower() == needle:
                        return (
                            key,
                            int(info["id"]),
                            bool(info.get("is_channel")),
                            info,
                        )
            return None

        if raw.startswith("channel:"):
            try:
                ch_id = int(raw.split(":", 1)[1])
            except ValueError:
                return None
            info = chat_meta.get(raw) or chat_banned.get(raw)
            return (raw, ch_id, True, info)

        try:
            user_id = int(raw)
        except ValueError:
            return None
        key = str(user_id)
        info = chat_meta.get(key) or chat_banned.get(key)
        return (key, user_id, False, info)

    reply = message.reply_to_message if message else None
    if reply and chat:
        if reply.sender_chat and reply.sender_chat.id != chat.id:
            key = f"channel:{reply.sender_chat.id}"
            info = chat_meta.get(key) or {
                "id": reply.sender_chat.id,
                "name": reply.sender_chat.title or "القناة",
                "username": (reply.sender_chat.username or "").lower(),
                "is_channel": True,
            }
            return (key, reply.sender_chat.id, True, info)
        if reply.from_user:
            target_user = reply.from_user
            key = str(target_user.id)
            info = chat_meta.get(key) or {
                "id": target_user.id,
                "name": target_user.first_name or "مستخدم",
                "username": (target_user.username or "").lower(),
                "is_channel": False,
            }
            return (key, target_user.id, False, info)

    return None


async def warns_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not await _require_group_admin(update, context):
        return

    chat = update.effective_chat
    message = update.effective_message
    if not chat or not message:
        return

    chat_key = str(chat.id)
    chat_warnings = warnings_store.get(chat_key, {})
    chat_meta = offenders_meta.get(chat_key, {})
    chat_banned = banned_store.get(chat_key, {})

    active_warns = [
        (key, count) for key, count in chat_warnings.items() if count > 0
    ]

    lines = ["📋 <b>سجل المخالفات في المجموعة</b>\n", "<b>⚠️ المحذرون حالياً:</b>"]
    if active_warns:
        for key, count in active_warns:
            mention = _format_offender_mention(key, chat_meta.get(key))
            lines.append(
                f"• {mention} — ({count}/{MAX_WARNINGS}) | ID: <code>{html.escape(key)}</code>"
            )
    else:
        lines.append("• لا يوجد أعضاء محذرون حالياً.")

    lines.append("\n<b>🚫 المحظورون (بواسطة البوت):</b>")
    if chat_banned:
        for key, info in chat_banned.items():
            mention = _format_offender_mention(key, info)
            lines.append(f"• {mention} | ID: <code>{html.escape(key)}</code>")
    else:
        lines.append("• لا يوجد أعضاء محظورون حالياً.")

    lines.append(
        "\n<i>لإزالة تحذير واحد:</i> <code>/unwarn ID</code> (أو بالرد على رسالة العضو)\n"
        "<i>لفك الحظر:</i> <code>/unban ID</code>"
    )

    try:
        await message.reply_text("\n".join(lines), parse_mode=ParseMode.HTML)
    except TelegramError as exc:
        logger.warning("Failed to send /warns list in chat %s: %s", chat.id, exc)


async def bans_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not await _require_group_admin(update, context):
        return

    chat = update.effective_chat
    message = update.effective_message
    if not chat or not message:
        return

    chat_key = str(chat.id)
    chat_banned = banned_store.get(chat_key, {})

    lines = ["<b>🚫 قائمة المحظورين (بواسطة البوت):</b>"]
    if chat_banned:
        for key, info in chat_banned.items():
            mention = _format_offender_mention(key, info)
            lines.append(f"• {mention} | ID: <code>{html.escape(key)}</code>")
        lines.append("\n<i>لفك الحظر:</i> <code>/unban ID</code>")
    else:
        lines.append("• لا يوجد أعضاء محظورون مسجلون حالياً.")

    try:
        await message.reply_text("\n".join(lines), parse_mode=ParseMode.HTML)
    except TelegramError as exc:
        logger.warning("Failed to send /bans list in chat %s: %s", chat.id, exc)


async def unwarn_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not await _require_group_admin(update, context):
        return

    chat = update.effective_chat
    message = update.effective_message
    if not chat or not message:
        return

    chat_key = str(chat.id)
    resolved = _resolve_target(update, context, chat_key)
    if not resolved:
        await message.reply_text(
            "ℹ️ رد على رسالة العضو بـ <code>/unwarn</code> أو اكتب <code>/unwarn ID</code> (يمكنك نسخ الـ ID من <code>/warns</code>).",
            parse_mode=ParseMode.HTML,
        )
        return

    offender_key, _, _, info = resolved
    mention = _format_offender_mention(offender_key, info)
    chat_warnings = warnings_store.setdefault(chat_key, {})
    current = chat_warnings.get(offender_key, 0)

    if current <= 0:
        await message.reply_text(
            f"ℹ️ {mention} ليس لديه أي تحذيرات حالياً.",
            parse_mode=ParseMode.HTML,
        )
        return

    new_count = current - 1
    if new_count == 0:
        chat_warnings.pop(offender_key, None)
    else:
        chat_warnings[offender_key] = new_count

    logger.info(
        "Admin removed 1 warning from %s in chat %s (%s/%s).",
        offender_key,
        chat.id,
        new_count,
        MAX_WARNINGS,
    )
    await message.reply_text(
        f"✅ تم إزالة تحذير واحد من {mention}.\n"
        f"التحذيرات الحالية: ({new_count}/{MAX_WARNINGS}).",
        parse_mode=ParseMode.HTML,
    )


async def unban_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not await _require_group_admin(update, context):
        return

    chat = update.effective_chat
    message = update.effective_message
    if not chat or not message:
        return

    chat_key = str(chat.id)
    resolved = _resolve_target(update, context, chat_key)
    if not resolved:
        await message.reply_text(
            "ℹ️ اكتب <code>/unban ID</code> (يمكنك نسخ الـ ID من <code>/bans</code> أو <code>/warns</code>) أو رد على رسالة قديمة للعضو.",
            parse_mode=ParseMode.HTML,
        )
        return

    offender_key, target_id, is_channel, info = resolved
    mention = _format_offender_mention(offender_key, info)

    try:
        if is_channel:
            await context.bot.unban_chat_sender_chat(
                chat_id=chat.id,
                sender_chat_id=target_id,
            )
        else:
            await context.bot.unban_chat_member(
                chat_id=chat.id,
                user_id=target_id,
                only_if_banned=True,
            )
    except TelegramError as exc:
        logger.warning(
            "Failed to unban %s in chat %s: %s",
            offender_key,
            chat.id,
            exc,
        )
        await message.reply_text(
            f"⚠️ تعذر فك الحظر عن <code>{html.escape(offender_key)}</code>: {html.escape(str(exc))}",
            parse_mode=ParseMode.HTML,
        )
        return

    banned_store.get(chat_key, {}).pop(offender_key, None)
    warnings_store.get(chat_key, {}).pop(offender_key, None)
    logger.info("Admin unbanned %s in chat %s.", offender_key, chat.id)

    await message.reply_text(
        f"✅ تم فك الحظر عن {mention} (<code>{html.escape(offender_key)}</code>) ويمكنه الانضمام مجدداً.",
        parse_mode=ParseMode.HTML,
    )


async def error_handler(update: object, context: ContextTypes.DEFAULT_TYPE) -> None:
    logger.exception(
        "Unhandled exception while processing Telegram update:",
        exc_info=context.error,
    )


def build_ptb_app(bot_token: str) -> Application:
    application = Application.builder().token(bot_token).updater(None).build()
    application.add_handler(CommandHandler("start", start_command))
    application.add_handler(CommandHandler("rules", rules_command))
    application.add_handler(CommandHandler("warns", warns_command))
    application.add_handler(CommandHandler("bans", bans_command))
    application.add_handler(CommandHandler("unwarn", unwarn_command))
    application.add_handler(CommandHandler("unban", unban_command))
    register_game_handlers(application)
    application.add_handler(
        ChatMemberHandler(welcome_on_chat_member, ChatMemberHandler.CHAT_MEMBER)
    )
    application.add_handler(
        MessageHandler(filters.StatusUpdate.NEW_CHAT_MEMBERS, welcome_on_new_members)
    )
    application.add_handler(
        MessageHandler(
            (filters.TEXT | filters.CAPTION) & ~filters.COMMAND,
            moderate_message,
        )
    )
    application.add_error_handler(error_handler)
    return application


@asynccontextmanager
async def lifespan(fastapi_app: FastAPI):
    bot_token, webhook_url, webhook_secret = load_config()
    ptb_app = build_ptb_app(bot_token)

    fastapi_app.state.ptb_app = ptb_app
    fastapi_app.state.webhook_secret = webhook_secret

    await ptb_app.initialize()
    await ptb_app.start()
    try:
        await ptb_app.bot.set_webhook(
            url=f"{webhook_url}/webhook/{webhook_secret}",
            allowed_updates=Update.ALL_TYPES,
        )
        logger.info("Telegram webhook registered at %s/webhook/<secret>", webhook_url)
    except Exception:
        await ptb_app.stop()
        await ptb_app.shutdown()
        raise

    try:
        yield
    finally:
        await ptb_app.stop()
        await ptb_app.shutdown()
        logger.info("Telegram bot application shut down cleanly.")


app = FastAPI(title="3aldjia Moderation Bot", lifespan=lifespan)


@app.api_route("/", methods=["GET", "HEAD"])
@app.api_route("/health", methods=["GET", "HEAD"])
async def health_check():
    return {"status": "ok", "bot": "3aldjia"}


@app.post("/webhook/{secret}")
async def telegram_webhook(secret: str, request: Request) -> Response:
    expected_secret: str = getattr(request.app.state, "webhook_secret", "")
    if not expected_secret or not secrets.compare_digest(secret, expected_secret):
        return Response(status_code=403)

    ptb_app: Optional[Application] = getattr(request.app.state, "ptb_app", None)
    if ptb_app is None:
        return Response(status_code=503)

    try:
        data = await request.json()
    except Exception:
        return Response(status_code=400)

    if not isinstance(data, dict):
        return Response(status_code=400)

    try:
        update = Update.de_json(data, ptb_app.bot)
    except Exception as exc:
        logger.warning("Failed to deserialize Telegram update: %s", exc)
        return Response(status_code=400)

    if update is not None:
        await ptb_app.process_update(update)

    return Response(status_code=200)
