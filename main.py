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

GROUP_WELCOME_TEMPLATE = (
    "أهلاً بك {mention} في New Era 👓⚡️ (مع علجية المسؤولة الإدارية الصارمة).\n"
    "<blockquote>هنا ماكانش التمسخير وماكانش التأخير!\n"
    "• كلش يمشي بالنظام وبالمسطرة 📏\n"
    "• اللي يخدم نيشان نعاونوه، واللي يكثر الهدرة... يعرف واش يستناه 👀</blockquote>\n"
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


async def moderate_message(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    message = update.effective_message
    chat = update.effective_chat
    user = update.effective_user

    if not message or not chat:
        return

    # 1. Link moderation in groups & supergroups takes priority over call-out replies.
    if chat.type in (ChatType.GROUP, ChatType.SUPERGROUP) and contains_blocked_link(
        message
    ):
        if not await is_admin_or_anonymous(update, context):
            await _enforce_link_moderation(update, context)
            return

    # 2. Reply when someone calls 3aldjia (ignore edits to avoid duplicate replies).
    if update.message and is_calling_bot(update.message):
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
        mention = html.escape(sender_chat.title or "القناة")
    elif user:
        offender_key = str(user.id)
        safe_name = html.escape(user.first_name or "مستخدم")
        mention = f'<a href="tg://user?id={user.id}">{safe_name}</a>'
    else:
        return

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

        chat_warnings[offender_key] = 0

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


async def error_handler(update: object, context: ContextTypes.DEFAULT_TYPE) -> None:
    logger.exception(
        "Unhandled exception while processing Telegram update:",
        exc_info=context.error,
    )


def build_ptb_app(bot_token: str) -> Application:
    application = Application.builder().token(bot_token).updater(None).build()
    application.add_handler(CommandHandler("start", start_command))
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
