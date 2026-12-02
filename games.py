"""Interactive Algerian Medical QCM/QCS Quiz Game for 3aldjia Bot."""

import html
import logging
import random
import re
import time
from typing import Any, Optional

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Message, Update
from telegram.constants import ParseMode
from telegram.error import BadRequest, TelegramError
from telegram.ext import (
    Application,
    CallbackQueryHandler,
    CommandHandler,
    ContextTypes,
)

from questions_bank import MODULES_BY_YEAR, QUESTIONS, YEAR_LABELS, Question

logger = logging.getLogger("3aldjia.games")

GAMES_TRIGGER_PATTERN = re.compile(r"^\s*(?:ال)?[أاإ]لعاب\s*$", re.IGNORECASE)

OPTION_LETTERS = ("A", "B", "C", "D", "E", "F", "G", "H")

PRAISE_MESSAGES: tuple[str, ...] = (
    "مليح راك خباش 👏🔥",
    "يعطيك الصحة، باين كنت تريڤيزي ماشي غير تقصر 📚⚡",
    "هاكدا نبغيك، طبيب المستقبل صح 🩺✨",
    "برافو عليك! علجية فخورة بيك اليوم 👓🔥",
    "نيشان بالمليمتر! تخدم هكذا تجيبها بـ Mention 📏🏆",
)

ROAST_MESSAGES: tuple[str, ...] = (
    "واش هاد التخربيق؟ راك ناوي تعاود العام ولا كيفاش؟ 🤦‍♀️📉",
    "علجية راهي تشوف فيك... روح حل الكراس قبل ما نبلوكيك 📚👀",
    "إجابة كارثية! Rattrapage راه يسقسي عليك 💀📝",
    "حشمتني قدام الناس... عاود راجع الكور قبل ما نطردك! 👓💢",
    "ماشي هكذا نخرجو أطباء! سكر تيليفونك وروح تحفظ 📖⚡",
)

SESSION_TTL_SECONDS = 7200.0
MAX_SESSIONS = 500

# Active session state keyed by (chat_id, user_id, message_id).
game_sessions: dict[tuple[int, int, int], dict[str, Any]] = {}

# Tracks which user owns each game message: {(chat_id, message_id): (user_id, monotonic_ts)}
session_owners: dict[tuple[int, int], tuple[int, float]] = {}


def is_games_trigger(message: Message) -> bool:
    """Return True if message text is 'ألعاب' or 'العاب' (trimmed, case-insensitive)."""
    text = message.text or ""
    return bool(text and GAMES_TRIGGER_PATTERN.match(text))


def _prune_expired_state() -> None:
    now = time.monotonic()

    expired_sessions = [
        key
        for key, state in game_sessions.items()
        if now - state.get("updated_at", 0.0) > SESSION_TTL_SECONDS
    ]
    for key in expired_sessions:
        game_sessions.pop(key, None)

    expired_owners = [
        key
        for key, (_, ts) in session_owners.items()
        if now - ts > SESSION_TTL_SECONDS
    ]
    for key in expired_owners:
        session_owners.pop(key, None)

    if len(game_sessions) > MAX_SESSIONS:
        oldest = sorted(
            game_sessions.items(), key=lambda item: item[1].get("updated_at", 0.0)
        )
        for key, _ in oldest[: len(game_sessions) - MAX_SESSIONS]:
            game_sessions.pop(key, None)


def _letter_for_index(idx: int) -> str:
    if 0 <= idx < len(OPTION_LETTERS):
        return OPTION_LETTERS[idx]
    return str(idx + 1)


def _strip_leading_letter(option_text: str) -> str:
    """Remove leading 'A. ' / 'A) ' prefix if present so display never duplicates letters."""
    return re.sub(r"^[A-Ha-h]\s*[.)\-:]\s*", "", option_text.strip())


def _build_games_menu_text() -> str:
    return (
        "🎮 <b>ألعاب New Era</b> — تحت إشراف علجية 👓⚡️\n"
        "<blockquote>ماكانش غير التقصار، هنا نلعبو ونريڤيزيو بالنظام! 📏</blockquote>\n"
        "اختر اللعبة للبدء:"
    )


def _build_games_menu_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton(
                    "🩺 QCM / QCS Médecine (Algérie)",
                    callback_data="game:med:start",
                )
            ]
        ]
    )


def _build_year_selection_text() -> str:
    return (
        "🩺 <b>QCM / QCS Médecine (Algérie)</b>\n"
        "اختر <b>السنة الدراسية</b> اللي راك تقرا فيها (ولا راك حاب تريڤيزيها):"
    )


def _build_year_selection_keyboard() -> InlineKeyboardMarkup:
    years = ["1", "2", "3", "4", "5", "6"]
    rows: list[list[InlineKeyboardButton]] = []
    for i in range(0, len(years), 2):
        row = [
            InlineKeyboardButton(
                f"🎓 {YEAR_LABELS[y]}",
                callback_data=f"game:med:year:{y}",
            )
            for y in years[i : i + 2]
        ]
        rows.append(row)
    rows.append([InlineKeyboardButton("⬅️ رجوع", callback_data="game:med:menu")])
    return InlineKeyboardMarkup(rows)


def _build_module_selection_text(year: str) -> str:
    year_label = YEAR_LABELS.get(year, f"{year}ème Année")
    return (
        f"🩺 <b>{html.escape(year_label)} — اختيار الموديل</b>\n"
        "اختر المادة اللي حاب تتحدى فيها روحك 👇"
    )


def _build_module_selection_keyboard(year: str) -> InlineKeyboardMarkup:
    modules = MODULES_BY_YEAR.get(year, [])
    rows: list[list[InlineKeyboardButton]] = [
        [
            InlineKeyboardButton(
                f"📘 {mod_name}",
                callback_data=f"game:med:mod:{year}:{idx}",
            )
        ]
        for idx, mod_name in enumerate(modules)
    ]
    rows.append([InlineKeyboardButton("⬅️ رجوع", callback_data="game:med:start")])
    return InlineKeyboardMarkup(rows)


def _pick_random_question(
    year: str, module: str, seen_ids: set[str]
) -> Optional[Question]:
    pool = [q for q in QUESTIONS if q["year"] == year and q["module"] == module]
    if not pool:
        # Fallback to any question in the same academic year.
        pool = [q for q in QUESTIONS if q["year"] == year]
    if not pool:
        pool = list(QUESTIONS)
    if not pool:
        return None

    unseen = [q for q in pool if q["id"] not in seen_ids]
    if not unseen:
        # Reset seen history for this pool once all questions have been played.
        for q in pool:
            seen_ids.discard(q["id"])
        unseen = pool

    return random.choice(unseen)


def _format_question_text(
    question: Question, selected_year: str, selected_module: str
) -> str:
    year_label = YEAR_LABELS.get(question["year"], f"{question['year']}ème Année")
    q_type = question["type"].upper()
    type_hint = (
        "QCS — إجابة واحدة صحيحة"
        if q_type == "QCS"
        else "QCM — اختر كل الإجابات الصحيحة ثم اضغط تأكيد"
    )

    fallback_note = ""
    if question["module"] != selected_module:
        fallback_note = (
            f"\n<i>(سؤال من موديل {html.escape(question['module'])} — نفس السنة)</i>"
        )

    options_lines = [
        f"<b>{_letter_for_index(idx)}.</b> {html.escape(_strip_leading_letter(opt))}"
        for idx, opt in enumerate(question["options"])
    ]

    return (
        f"🩺 <b>{html.escape(year_label)} — {html.escape(selected_module)}</b>"
        f"{fallback_note}\n"
        f"<code>{type_hint}</code>\n\n"
        f"❓ <b>{html.escape(question['question'])}</b>\n\n"
        + "\n".join(options_lines)
    )


def _build_question_keyboard(
    question: Question, selected_indices: set[int]
) -> InlineKeyboardMarkup:
    q_type = question["type"].upper()
    num_options = len(question["options"])
    rows: list[list[InlineKeyboardButton]] = []

    if q_type == "QCS":
        btn_row = [
            InlineKeyboardButton(
                _letter_for_index(idx),
                callback_data=f"game:med:qcs:{idx}",
            )
            for idx in range(num_options)
        ]
        rows.append(btn_row)
    else:
        btn_row = [
            InlineKeyboardButton(
                f"{'✅' if idx in selected_indices else '⬜'} {_letter_for_index(idx)}",
                callback_data=f"game:med:tog:{idx}",
            )
            for idx in range(num_options)
        ]
        rows.append(btn_row)
        rows.append(
            [
                InlineKeyboardButton(
                    "✅ تأكيد الإجابة (Valider)",
                    callback_data="game:med:submit",
                )
            ]
        )

    rows.append(
        [
            InlineKeyboardButton(
                "📚 تغيير العام / الموديل",
                callback_data="game:med:start",
            )
        ]
    )
    return InlineKeyboardMarkup(rows)


def _format_result_text(
    question: Question,
    chosen_indices: list[int],
    is_correct: bool,
    correct_count: int,
    total_count: int,
) -> str:
    year_label = YEAR_LABELS.get(question["year"], f"{question['year']}ème Année")
    q_type = question["type"].upper()
    reaction = (
        random.choice(PRAISE_MESSAGES)
        if is_correct
        else random.choice(ROAST_MESSAGES)
    )
    status_header = (
        f"✅ <b>إجابة صحيحة!</b> {reaction}"
        if is_correct
        else f"❌ <b>إجابة خاطئة!</b> {reaction}"
    )

    chosen_letters = ", ".join(_letter_for_index(i) for i in sorted(chosen_indices))
    correct_indices = sorted(question["correct"])
    correct_lines = [
        f"• <b>{_letter_for_index(i)}.</b> "
        f"{html.escape(_strip_leading_letter(question['options'][i]))}"
        for i in correct_indices
        if 0 <= i < len(question["options"])
    ]

    return (
        f"🩺 <b>{html.escape(year_label)} — {html.escape(question['module'])}</b> "
        f"| <code>{q_type}</code>\n\n"
        f"{status_header}\n\n"
        f"❓ {html.escape(question['question'])}\n"
        f"🎯 <b>اختيارك:</b> <code>{html.escape(chosen_letters)}</code>\n\n"
        f"<blockquote><b>✔️ الإجابة الصحيحة:</b>\n"
        + "\n".join(correct_lines)
        + f"</blockquote>\n"
        f"💡 <b>الشرح:</b> {html.escape(question['explanation'])}\n\n"
        f"📊 <b>رصيدك في الجلسة:</b> {correct_count}/{total_count}"
    )


def _build_result_keyboard(year: str, mod_idx: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton(
                    "🔄 سؤال آخر (نفس الموديل)",
                    callback_data=f"game:med:next:{year}:{mod_idx}",
                )
            ],
            [
                InlineKeyboardButton(
                    "📖 موديل آخر",
                    callback_data=f"game:med:year:{year}",
                ),
                InlineKeyboardButton(
                    "📚 تغيير العام / الموديل",
                    callback_data="game:med:start",
                ),
            ],
        ]
    )


async def _safe_edit_message(
    query: Any,
    text: str,
    reply_markup: InlineKeyboardMarkup,
) -> None:
    try:
        await query.edit_message_text(
            text=text,
            parse_mode=ParseMode.HTML,
            reply_markup=reply_markup,
        )
    except BadRequest as exc:
        if "message is not modified" not in str(exc).lower():
            logger.warning("Failed to edit game message: %s", exc)
    except TelegramError as exc:
        logger.warning("TelegramError while editing game message: %s", exc)


async def _safe_edit_markup(
    query: Any,
    reply_markup: InlineKeyboardMarkup,
) -> None:
    try:
        await query.edit_message_reply_markup(reply_markup=reply_markup)
    except BadRequest as exc:
        if "message is not modified" not in str(exc).lower():
            logger.warning("Failed to update game keyboard: %s", exc)
    except TelegramError as exc:
        logger.warning("TelegramError while updating game keyboard: %s", exc)


async def games_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    message = update.effective_message
    chat = update.effective_chat
    user = update.effective_user
    if not message or not chat:
        return

    _prune_expired_state()

    try:
        sent = await message.reply_text(
            _build_games_menu_text(),
            parse_mode=ParseMode.HTML,
            reply_markup=_build_games_menu_keyboard(),
        )
    except TelegramError as exc:
        logger.warning("Failed to send games menu in chat %s: %s", chat.id, exc)
        return

    if user and sent:
        session_owners[(chat.id, sent.message_id)] = (user.id, time.monotonic())


async def _start_question_for_module(
    query: Any,
    chat_id: int,
    user_id: int,
    message_id: int,
    year: str,
    mod_idx: int,
) -> None:
    modules = MODULES_BY_YEAR.get(year)
    if not modules or not (0 <= mod_idx < len(modules)):
        await query.answer("⚠️ الموديل غير صالح، عاود الاختيار.", show_alert=True)
        return

    module_name = modules[mod_idx]
    session_key = (chat_id, user_id, message_id)
    prev_session = game_sessions.get(session_key, {})
    seen_ids: set[str] = set(prev_session.get("seen_ids", set()))
    correct_count: int = int(prev_session.get("correct_count", 0))
    total_count: int = int(prev_session.get("total_count", 0))

    question = _pick_random_question(year, module_name, seen_ids)
    if not question:
        await query.answer("⚠️ لا توجد أسئلة متوفرة حالياً.", show_alert=True)
        return

    seen_ids.add(question["id"])
    selected_indices: set[int] = set()

    game_sessions[session_key] = {
        "year": year,
        "mod_idx": mod_idx,
        "module": module_name,
        "question": question,
        "selected": selected_indices,
        "answered": False,
        "seen_ids": seen_ids,
        "correct_count": correct_count,
        "total_count": total_count,
        "updated_at": time.monotonic(),
    }
    session_owners[(chat_id, message_id)] = (user_id, time.monotonic())

    await query.answer()
    await _safe_edit_message(
        query,
        _format_question_text(question, year, module_name),
        _build_question_keyboard(question, selected_indices),
    )


async def _grade_session(
    query: Any,
    session: dict[str, Any],
    chosen_indices: list[int],
) -> None:
    question: Question = session["question"]
    expected = sorted(question["correct"])
    chosen_sorted = sorted(set(chosen_indices))
    is_correct = chosen_sorted == expected

    session["answered"] = True
    session["total_count"] = int(session.get("total_count", 0)) + 1
    if is_correct:
        session["correct_count"] = int(session.get("correct_count", 0)) + 1
    session["updated_at"] = time.monotonic()

    result_text = _format_result_text(
        question=question,
        chosen_indices=chosen_sorted,
        is_correct=is_correct,
        correct_count=session["correct_count"],
        total_count=session["total_count"],
    )
    keyboard = _build_result_keyboard(session["year"], session["mod_idx"])

    await query.answer("✅ صحيح!" if is_correct else "❌ خطأ!")
    await _safe_edit_message(query, result_text, keyboard)


async def handle_game_callback(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> None:
    query = update.callback_query
    if not query or not query.data:
        return

    message = query.message
    user = query.from_user
    if not message or not user:
        await query.answer()
        return

    chat_id = message.chat.id
    message_id = message.message_id
    user_id = user.id
    data = query.data

    _prune_expired_state()

    # Enforce per-player ownership so other group members cannot hijack an active game.
    owner_entry = session_owners.get((chat_id, message_id))
    if owner_entry is not None:
        owner_id, _ = owner_entry
        if owner_id != user_id:
            await query.answer(
                "⛔ هاد اللعبة تاع شخص آخر! اكتب ألعاب أو /games باش تبدا لعبتك الخاصة 👓⚡️",
                show_alert=True,
            )
            return
    else:
        session_owners[(chat_id, message_id)] = (user_id, time.monotonic())

    parts = data.split(":")
    if len(parts) < 3 or parts[0] != "game" or parts[1] != "med":
        await query.answer()
        return

    action = parts[2]

    if action == "menu":
        await query.answer()
        await _safe_edit_message(
            query,
            _build_games_menu_text(),
            _build_games_menu_keyboard(),
        )
        return

    if action == "start":
        await query.answer()
        await _safe_edit_message(
            query,
            _build_year_selection_text(),
            _build_year_selection_keyboard(),
        )
        return

    if action == "year" and len(parts) == 4:
        year = parts[3]
        if year not in MODULES_BY_YEAR:
            await query.answer("⚠️ سنة غير صالحة.", show_alert=True)
            return
        await query.answer()
        await _safe_edit_message(
            query,
            _build_module_selection_text(year),
            _build_module_selection_keyboard(year),
        )
        return

    if action in ("mod", "next") and len(parts) == 5:
        year = parts[3]
        try:
            mod_idx = int(parts[4])
        except ValueError:
            await query.answer("⚠️ اختيار غير صالح.", show_alert=True)
            return
        await _start_question_for_module(
            query, chat_id, user_id, message_id, year, mod_idx
        )
        return

    session_key = (chat_id, user_id, message_id)
    session = game_sessions.get(session_key)
    if not session:
        await query.answer(
            "⌛ انتهت الجلسة (تم إعادة تشغيل البوت). اكتب ألعاب للبدء من جديد!",
            show_alert=True,
        )
        return

    if session.get("answered"):
        await query.answer("ℹ️ تم تصحيح هذا السؤال بالفعل! اضغط سؤال آخر.")
        return

    question: Question = session["question"]
    num_options = len(question["options"])

    if action == "qcs" and len(parts) == 4:
        if question["type"].upper() != "QCS":
            await query.answer()
            return
        try:
            opt_idx = int(parts[3])
        except ValueError:
            await query.answer()
            return
        if not (0 <= opt_idx < num_options):
            await query.answer()
            return
        await _grade_session(query, session, [opt_idx])
        return

    if action == "tog" and len(parts) == 4:
        if question["type"].upper() != "QCM":
            await query.answer()
            return
        try:
            opt_idx = int(parts[3])
        except ValueError:
            await query.answer()
            return
        if not (0 <= opt_idx < num_options):
            await query.answer()
            return

        selected: set[int] = session["selected"]
        if opt_idx in selected:
            selected.remove(opt_idx)
        else:
            selected.add(opt_idx)
        session["updated_at"] = time.monotonic()

        await query.answer()
        await _safe_edit_markup(query, _build_question_keyboard(question, selected))
        return

    if action == "submit":
        if question["type"].upper() != "QCM":
            await query.answer()
            return
        selected = session["selected"]
        if not selected:
            await query.answer(
                "⚠️ اختر إجابة واحدة على الأقل قبل التأكيد!",
                show_alert=True,
            )
            return
        await _grade_session(query, session, list(selected))
        return

    await query.answer()


def register_game_handlers(application: Application) -> None:
    """Register /games command and inline-keyboard callback handlers on the PTB application."""
    application.add_handler(CommandHandler("games", games_command))
    application.add_handler(
        CallbackQueryHandler(handle_game_callback, pattern=r"^game:med:")
    )
