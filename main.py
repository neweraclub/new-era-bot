import html
import logging
import os
import re
import secrets
from contextlib import asynccontextmanager
from typing import Optional

from fastapi import FastAPI, Request, Response
from telegram import Message, Update
from telegram.constants import ChatMemberStatus, ChatType, ParseMode
from telegram.error import TelegramError
from telegram.ext import (
    Application,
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

BLOCKED_LINK_PATTERN = re.compile(
    r"(?<![a-z0-9_.-])(?:https?://)?(?:www\.)?"
    r"(?:(?:t\.me|telegram\.me|telegram\.dog)/medsparkouargula(?![a-z0-9_])(?:/[^\s]*)?"
    r"|(?:[a-z0-9-]+\.)*medspark\.online(?![a-z0-9-])(?:/[^\s]*)?)",
    re.IGNORECASE,
)

MAX_WARNINGS = 3

# In-memory warning tracker: {chat_id: {offender_key: count}}
warnings_store: dict[str, dict[str, int]] = {}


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


async def moderate_message(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    message = update.effective_message
    chat = update.effective_chat
    user = update.effective_user

    if not message or not chat or chat.type not in (ChatType.GROUP, ChatType.SUPERGROUP):
        return

    if not contains_blocked_link(message):
        return

    if await is_admin_or_anonymous(update, context):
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
