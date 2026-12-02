"""Interactive Algerian Medical QCM/QCS Quiz (FR / EN) & Personalized Roast Game for 3aldjia Bot."""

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

from extra_games_bank import (
    EMOJI_RIDDLES,
    GENERAL_BATTLE_QUESTIONS,
    EmojiRiddle,
)
from questions_bank import (
    MODULES_BY_YEAR,
    QUESTIONS,
    YEAR_LABELS,
    LocalizedQuestion,
    Question,
    get_module_name,
)
from roasts_bank import DEFAULT_ROASTS, find_roast_profile

logger = logging.getLogger("3aldjia.games")

GAMES_TRIGGER_PATTERN = re.compile(r"^\s*(?:ال)?[أاإ]لعاب\s*$", re.IGNORECASE)

VALID_LANGS = ("fr", "en")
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

# Tracks seen roast indices per (chat_id, user_id) so players see all 10 before repeating.
roast_seen_indices: dict[tuple[int, int], tuple[set[int], float]] = {}

# Active solo emoji riddle sessions keyed by (chat_id, user_id, message_id).
emoji_sessions: dict[tuple[int, int, int], dict[str, Any]] = {}

# Active group speed battle rounds keyed by (chat_id, message_id) — open to all group members.
battle_rounds: dict[tuple[int, int], dict[str, Any]] = {}

# Per-chat speed battle leaderboard: {chat_id: {user_id: {"name": str, "points": int}}}
battle_leaderboard: dict[int, dict[int, dict[str, Any]]] = {}

# Recent speed battle question IDs per chat to avoid immediate repeats.
battle_seen_ids: dict[int, set[str]] = {}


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

    expired_roasts = [
        key
        for key, (_, ts) in roast_seen_indices.items()
        if now - ts > SESSION_TTL_SECONDS
    ]
    for key in expired_roasts:
        roast_seen_indices.pop(key, None)

    expired_emoji = [
        key
        for key, state in emoji_sessions.items()
        if now - state.get("updated_at", 0.0) > SESSION_TTL_SECONDS
    ]
    for key in expired_emoji:
        emoji_sessions.pop(key, None)

    expired_battles = [
        key
        for key, state in battle_rounds.items()
        if now - state.get("updated_at", 0.0) > SESSION_TTL_SECONDS
    ]
    for key in expired_battles:
        battle_rounds.pop(key, None)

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


def _get_localized_question(question: Question, lang: str) -> LocalizedQuestion:
    if lang == "en" and "en" in question:
        return question["en"]
    return question["fr"]


def _year_label(year: str, lang: str) -> str:
    lang_map = YEAR_LABELS.get(lang, YEAR_LABELS["fr"])
    return lang_map.get(year, f"{year}ème Année")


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
            ],
            [
                InlineKeyboardButton(
                    "🧩 خمن المرض بالإيموجي",
                    callback_data="game:emoji:start",
                )
            ],
            [
                InlineKeyboardButton(
                    "⚡ تحدي السرعة الجماعي",
                    callback_data="game:battle:menu",
                )
            ],
            [
                InlineKeyboardButton(
                    "🔥 اقصفني يا علجية (Roast)",
                    callback_data="game:roast:hit",
                )
            ],
        ]
    )


def _build_language_selection_text() -> str:
    return (
        "🩺 <b>QCM / QCS Médecine (Algérie)</b>\n"
        "اختر <b>لغة الأسئلة والموديلات</b> / Choose your quiz language:"
    )


def _build_language_selection_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton("🇫🇷 Français", callback_data="game:med:lang:fr"),
                InlineKeyboardButton("🇬🇧 English", callback_data="game:med:lang:en"),
            ],
            [InlineKeyboardButton("⬅️ رجوع", callback_data="game:med:menu")],
        ]
    )


def _build_year_selection_text(lang: str) -> str:
    lang_badge = "🇬🇧 English" if lang == "en" else "🇫🇷 Français"
    return (
        f"🩺 <b>QCM / QCS Médecine (Algérie)</b> | {lang_badge}\n"
        "اختر <b>السنة الدراسية</b> (البرنامج الرسمي للطب في الجزائر):"
    )


def _build_year_selection_keyboard(lang: str) -> InlineKeyboardMarkup:
    years = ["1", "2", "3", "4", "5", "6"]
    rows: list[list[InlineKeyboardButton]] = []
    for i in range(0, len(years), 2):
        row = [
            InlineKeyboardButton(
                f"🎓 {_year_label(y, lang)}",
                callback_data=f"game:med:year:{lang}:{y}",
            )
            for y in years[i : i + 2]
        ]
        rows.append(row)
    rows.append([InlineKeyboardButton("⬅️ تغيير اللغة", callback_data="game:med:start")])
    return InlineKeyboardMarkup(rows)


def _build_module_selection_text(lang: str, year: str) -> str:
    lang_badge = "🇬🇧 EN" if lang == "en" else "🇫🇷 FR"
    return (
        f"🩺 <b>{html.escape(_year_label(year, lang))}</b> ({lang_badge}) — <b>اختيار الموديل</b>\n"
        "اختر المادة اللي حاب تتحدى فيها روحك 👇"
    )


def _build_module_selection_keyboard(lang: str, year: str) -> InlineKeyboardMarkup:
    modules = MODULES_BY_YEAR.get(year, [])
    rows: list[list[InlineKeyboardButton]] = [
        [
            InlineKeyboardButton(
                f"📘 {mod['en'] if lang == 'en' else mod['fr']}",
                callback_data=f"game:med:mod:{lang}:{year}:{idx}",
            )
        ]
        for idx, mod in enumerate(modules)
    ]
    rows.append([InlineKeyboardButton("⬅️ رجوع", callback_data=f"game:med:lang:{lang}")])
    return InlineKeyboardMarkup(rows)


def _pick_random_question(
    year: str, module_key: str, seen_ids: set[str]
) -> Optional[Question]:
    pool = [q for q in QUESTIONS if q["year"] == year and q["module_key"] == module_key]
    if not pool:
        pool = [q for q in QUESTIONS if q["year"] == year]
    if not pool:
        pool = list(QUESTIONS)
    if not pool:
        return None

    unseen = [q for q in pool if q["id"] not in seen_ids]
    if not unseen:
        for q in pool:
            seen_ids.discard(q["id"])
        unseen = pool

    return random.choice(unseen)


def _format_question_text(
    question: Question, lang: str, selected_module_key: str
) -> str:
    loc = _get_localized_question(question, lang)
    year_label = _year_label(question["year"], lang)
    selected_mod_name = get_module_name(selected_module_key, lang)
    actual_mod_name = get_module_name(question["module_key"], lang)
    q_type = question["type"].upper()

    if q_type == "QCS":
        type_hint = (
            "QCS — Single Choice (1 correct answer)"
            if lang == "en"
            else "QCS — إجابة واحدة صحيحة"
        )
    else:
        type_hint = (
            "QCM — Multiple Choice (select all correct answers, then Submit)"
            if lang == "en"
            else "QCM — اختر كل الإجابات الصحيحة ثم اضغط تأكيد"
        )

    fallback_note = ""
    if question["module_key"] != selected_module_key:
        fallback_note = (
            f"\n<i>(Question from {html.escape(actual_mod_name)} — same year)</i>"
            if lang == "en"
            else f"\n<i>(سؤال من موديل {html.escape(actual_mod_name)} — نفس السنة)</i>"
        )

    options_lines = [
        f"<b>{_letter_for_index(idx)}.</b> {html.escape(_strip_leading_letter(opt))}"
        for idx, opt in enumerate(loc["options"])
    ]

    return (
        f"🩺 <b>{html.escape(year_label)} — {html.escape(selected_mod_name)}</b>"
        f"{fallback_note}\n"
        f"<code>{type_hint}</code>\n\n"
        f"❓ <b>{html.escape(loc['question'])}</b>\n\n"
        + "\n".join(options_lines)
    )


def _build_question_keyboard(
    question: Question, lang: str, selected_indices: set[int]
) -> InlineKeyboardMarkup:
    loc = _get_localized_question(question, lang)
    q_type = question["type"].upper()
    num_options = len(loc["options"])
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
        submit_label = (
            "✅ تأكيد الإجابة (Submit)"
            if lang == "en"
            else "✅ تأكيد الإجابة (Valider)"
        )
        rows.append(
            [InlineKeyboardButton(submit_label, callback_data="game:med:submit")]
        )

    rows.append(
        [
            InlineKeyboardButton(
                "📚 تغيير العام / اللغة",
                callback_data="game:med:start",
            )
        ]
    )
    return InlineKeyboardMarkup(rows)


def _format_result_text(
    question: Question,
    lang: str,
    chosen_indices: list[int],
    is_correct: bool,
    correct_count: int,
    total_count: int,
) -> str:
    loc = _get_localized_question(question, lang)
    year_label = _year_label(question["year"], lang)
    mod_name = get_module_name(question["module_key"], lang)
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
        f"{html.escape(_strip_leading_letter(loc['options'][i]))}"
        for i in correct_indices
        if 0 <= i < len(loc["options"])
    ]

    return (
        f"🩺 <b>{html.escape(year_label)} — {html.escape(mod_name)}</b> "
        f"| <code>{q_type}</code>\n\n"
        f"{status_header}\n\n"
        f"❓ {html.escape(loc['question'])}\n"
        f"🎯 <b>اختيارك:</b> <code>{html.escape(chosen_letters)}</code>\n\n"
        f"<blockquote><b>✔️ الإجابة الصحيحة:</b>\n"
        + "\n".join(correct_lines)
        + f"</blockquote>\n"
        f"💡 <b>الشرح:</b> {html.escape(loc['explanation'])}\n\n"
        f"📊 <b>رصيدك في الجلسة:</b> {correct_count}/{total_count}"
    )


def _build_result_keyboard(lang: str, year: str, mod_idx: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton(
                    "🔄 سؤال آخر (نفس الموديل)",
                    callback_data=f"game:med:next:{lang}:{year}:{mod_idx}",
                )
            ],
            [
                InlineKeyboardButton(
                    "📖 موديل آخر",
                    callback_data=f"game:med:year:{lang}:{year}",
                ),
                InlineKeyboardButton(
                    "📚 تغيير العام / اللغة",
                    callback_data="game:med:start",
                ),
            ],
        ]
    )


def _pick_roast_for_user(
    chat_id: int,
    user_id: int,
    roasts_pool: list[str],
) -> tuple[str, int, int]:
    """Pick a random unseen roast from roasts_pool, cycling through all before repeating."""
    total = len(roasts_pool)
    key = (chat_id, user_id)
    seen, _ = roast_seen_indices.get(key, (set(), 0.0))

    unseen = [idx for idx in range(total) if idx not in seen]
    if not unseen:
        seen = set()
        unseen = list(range(total))

    chosen_idx = random.choice(unseen)
    seen.add(chosen_idx)
    roast_seen_indices[key] = (seen, time.monotonic())
    return roasts_pool[chosen_idx], len(seen), total


def _build_roast_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        [
            [InlineKeyboardButton("🔥 قصف آخر!", callback_data="game:roast:hit")],
            [InlineKeyboardButton("⬅️ رجوع للألعاب", callback_data="game:med:menu")],
        ]
    )


# ==================== Medical Emoji Riddle Helpers ====================


def _pick_emoji_riddle(seen_ids: set[str]) -> Optional[EmojiRiddle]:
    if not EMOJI_RIDDLES:
        return None
    unseen = [r for r in EMOJI_RIDDLES if r["id"] not in seen_ids]
    if not unseen:
        seen_ids.clear()
        unseen = list(EMOJI_RIDDLES)
    return random.choice(unseen)


def _format_emoji_question_text(
    riddle: EmojiRiddle, shuffled_options: list[str]
) -> str:
    option_lines = [
        f"<b>{_letter_for_index(i)}.</b> {html.escape(opt)}"
        for i, opt in enumerate(shuffled_options)
    ]
    return (
        "🧩 <b>خمن المرض بالإيموجي!</b>\n"
        f"<i>التخصص: {html.escape(riddle['hint'])}</i>\n\n"
        f"<blockquote>{riddle['emojis']}</blockquote>\n\n"
        + "\n".join(option_lines)
    )


def _build_emoji_question_keyboard(num_options: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton(
                    _letter_for_index(i), callback_data=f"game:emoji:ans:{i}"
                )
                for i in range(num_options)
            ],
            [InlineKeyboardButton("⬅️ رجوع للألعاب", callback_data="game:med:menu")],
        ]
    )


def _build_emoji_result_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        [
            [InlineKeyboardButton("🔄 لغز إيموجي آخر", callback_data="game:emoji:next")],
            [InlineKeyboardButton("⬅️ رجوع للألعاب", callback_data="game:med:menu")],
        ]
    )


# ==================== Group Speed Battle Helpers ====================


def _build_battle_menu_text() -> str:
    return (
        "⚡ <b>تحدي السرعة الجماعي!</b>\n"
        "<blockquote>كل أعضاء المجموعة يتنافسو في نفس الوقت — "
        "أول واحد يضغط على الإجابة الصحيحة يربح نقطة في <b>🏆 ترتيب الخباشين</b>!\n"
        "• كل عضو عندو محاولة واحدة فقط في كل سؤال 👀</blockquote>\n"
        "اختر نوع التحدي:"
    )


def _build_battle_menu_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton(
                    "🩺 تحدي طبي سريع (Medical)",
                    callback_data="game:battle:start:med",
                )
            ],
            [
                InlineKeyboardButton(
                    "🌍 ثقافة عامة (General)",
                    callback_data="game:battle:start:gen",
                )
            ],
            [
                InlineKeyboardButton(
                    "🏆 ترتيب الخباشين (Leaderboard)",
                    callback_data="game:battle:board",
                )
            ],
            [InlineKeyboardButton("⬅️ رجوع للألعاب", callback_data="game:med:menu")],
        ]
    )


def _format_leaderboard_lines(chat_id: int, limit: int = 5) -> str:
    board = battle_leaderboard.get(chat_id, {})
    if not board:
        return "• ماكانش نقاط مازال — كون أول خباش في الترتيب! 🔥"

    medals = ("🥇", "🥈", "🥉")
    ranked = sorted(
        board.items(), key=lambda item: int(item[1].get("points", 0)), reverse=True
    )[:limit]
    lines: list[str] = []
    for rank, (uid, info) in enumerate(ranked):
        prefix = medals[rank] if rank < 3 else f"{rank + 1}."
        safe_name = html.escape(str(info.get("name") or uid))
        mention = f'<a href="tg://user?id={uid}">{safe_name}</a>'
        pts = int(info.get("points", 0))
        lines.append(f"{prefix} {mention} — <b>{pts}</b> نقطة")
    return "\n".join(lines)


def _pick_battle_question(chat_id: int, mode: str) -> Optional[dict[str, Any]]:
    seen = battle_seen_ids.setdefault(chat_id, set())

    if mode == "med":
        qcs_pool = [q for q in QUESTIONS if q["type"].upper() == "QCS"]
        if not qcs_pool:
            return None
        unseen = [q for q in qcs_pool if q["id"] not in seen]
        if not unseen:
            for q in qcs_pool:
                seen.discard(q["id"])
            unseen = qcs_pool
        chosen = random.choice(unseen)
        seen.add(chosen["id"])
        loc = chosen["fr"]
        clean_opts = [_strip_leading_letter(o) for o in loc["options"]]
        return {
            "id": chosen["id"],
            "badge": f"🩺 {get_module_name(chosen['module_key'], 'fr')}",
            "question": loc["question"],
            "options": clean_opts,
            "correct": chosen["correct"][0],
            "explanation": loc["explanation"],
        }

    if not GENERAL_BATTLE_QUESTIONS:
        return None
    unseen_g = [q for q in GENERAL_BATTLE_QUESTIONS if q["id"] not in seen]
    if not unseen_g:
        for q in GENERAL_BATTLE_QUESTIONS:
            seen.discard(q["id"])
        unseen_g = list(GENERAL_BATTLE_QUESTIONS)
    chosen_g = random.choice(unseen_g)
    seen.add(chosen_g["id"])
    return {
        "id": chosen_g["id"],
        "badge": "🌍 ثقافة عامة",
        "question": chosen_g["question"],
        "options": list(chosen_g["options"]),
        "correct": chosen_g["correct"],
        "explanation": chosen_g["explanation"],
    }


def _build_battle_question_keyboard(num_options: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton(
                    _letter_for_index(i), callback_data=f"game:battle:ans:{i}"
                )
                for i in range(num_options)
            ],
            [
                InlineKeyboardButton("🏆 الترتيب", callback_data="game:battle:board"),
                InlineKeyboardButton("⬅️ قائمة الألعاب", callback_data="game:med:menu"),
            ],
        ]
    )


def _build_battle_result_keyboard(mode: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton(
                    "⚡ جولة جديدة!", callback_data=f"game:battle:start:{mode}"
                )
            ],
            [
                InlineKeyboardButton(
                    "🏆 الترتيب الكامل", callback_data="game:battle:board"
                ),
                InlineKeyboardButton(
                    "⬅️ قائمة الألعاب", callback_data="game:med:menu"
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
    lang: str,
    year: str,
    mod_idx: int,
) -> None:
    modules = MODULES_BY_YEAR.get(year)
    if lang not in VALID_LANGS or not modules or not (0 <= mod_idx < len(modules)):
        await query.answer("⚠️ الموديل غير صالح، عاود الاختيار.", show_alert=True)
        return

    module_key = modules[mod_idx]["key"]
    session_key = (chat_id, user_id, message_id)
    prev_session = game_sessions.get(session_key, {})
    seen_ids: set[str] = set(prev_session.get("seen_ids", set()))
    correct_count: int = int(prev_session.get("correct_count", 0))
    total_count: int = int(prev_session.get("total_count", 0))

    question = _pick_random_question(year, module_key, seen_ids)
    if not question:
        await query.answer("⚠️ لا توجد أسئلة متوفرة حالياً.", show_alert=True)
        return

    seen_ids.add(question["id"])
    selected_indices: set[int] = set()

    game_sessions[session_key] = {
        "lang": lang,
        "year": year,
        "mod_idx": mod_idx,
        "module_key": module_key,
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
        _format_question_text(question, lang, module_key),
        _build_question_keyboard(question, lang, selected_indices),
    )


async def _grade_session(
    query: Any,
    session: dict[str, Any],
    chosen_indices: list[int],
) -> None:
    question: Question = session["question"]
    lang: str = session.get("lang", "fr")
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
        lang=lang,
        chosen_indices=chosen_sorted,
        is_correct=is_correct,
        correct_count=session["correct_count"],
        total_count=session["total_count"],
    )
    keyboard = _build_result_keyboard(lang, session["year"], session["mod_idx"])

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

    parts = data.split(":")
    if len(parts) < 3 or parts[0] != "game":
        await query.answer()
        return

    # Group Speed Battle is open to ALL members in the chat (no single-owner lock).
    if parts[1] == "battle":
        await _handle_battle_callback(query, parts, chat_id, user, message_id)
        return

    # Enforce per-player ownership for solo games (QCM, Roast, Emoji).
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

    if parts[1] == "emoji":
        await _handle_emoji_callback(query, parts, chat_id, user_id, message_id)
        return

    if parts[1] == "roast" and parts[2] == "hit":
        first = getattr(user, "first_name", None) or ""
        last = getattr(user, "last_name", None) or ""
        full_name = f"{first} {last}".strip() or first or "مستخدم"
        username = getattr(user, "username", None)
        mention = (
            f'<a href="tg://user?id={user_id}">{html.escape(first or full_name)}</a>'
        )

        profile = find_roast_profile(user_id, username, full_name)
        if profile:
            roast_text, seen_count, total = _pick_roast_for_user(
                chat_id, user_id, profile["roasts"]
            )
            text = (
                f"🔥 <b>قصف علجية الخاص لـ {mention}</b> ({seen_count}/{total})\n"
                f"<blockquote>{html.escape(roast_text)}</blockquote>\n"
                "ما تزعفش... علجية تقصف بالمحبة والنظام! 👓⚡️"
            )
        else:
            roast_text, _, _ = _pick_roast_for_user(chat_id, user_id, DEFAULT_ROASTS)
            text = (
                f"🔥 <b>قصف علجية لـ {mention}</b>\n"
                f"<blockquote>{html.escape(roast_text)}</blockquote>\n"
                f"<i>ما عندكش ملف قصف شخصي مازال — ابعث ملفك + ID (<code>{user_id}</code>) "
                "للأدمن باش نجهزولك 10 قصفات على مقاسك 👓🔥</i>"
            )

        await query.answer("🔥 جهّز روحك!")
        await _safe_edit_message(query, text, _build_roast_keyboard())
        return

    if parts[1] != "med":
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
            _build_language_selection_text(),
            _build_language_selection_keyboard(),
        )
        return

    if action == "lang" and len(parts) == 4:
        lang = parts[3]
        if lang not in VALID_LANGS:
            await query.answer("⚠️ لغة غير صالحة.", show_alert=True)
            return
        await query.answer()
        await _safe_edit_message(
            query,
            _build_year_selection_text(lang),
            _build_year_selection_keyboard(lang),
        )
        return

    if action == "year" and len(parts) == 5:
        lang, year = parts[3], parts[4]
        if lang not in VALID_LANGS or year not in MODULES_BY_YEAR:
            await query.answer("⚠️ سنة غير صالحة.", show_alert=True)
            return
        await query.answer()
        await _safe_edit_message(
            query,
            _build_module_selection_text(lang, year),
            _build_module_selection_keyboard(lang, year),
        )
        return

    if action in ("mod", "next") and len(parts) == 6:
        lang, year = parts[3], parts[4]
        try:
            mod_idx = int(parts[5])
        except ValueError:
            await query.answer("⚠️ اختيار غير صالح.", show_alert=True)
            return
        await _start_question_for_module(
            query, chat_id, user_id, message_id, lang, year, mod_idx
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
    lang = session.get("lang", "fr")
    loc = _get_localized_question(question, lang)
    num_options = len(loc["options"])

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
        await _safe_edit_markup(
            query, _build_question_keyboard(question, lang, selected)
        )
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


async def _handle_emoji_callback(
    query: Any,
    parts: list[str],
    chat_id: int,
    user_id: int,
    message_id: int,
) -> None:
    action = parts[2]
    skey = (chat_id, user_id, message_id)

    if action in ("start", "next"):
        prev = emoji_sessions.get(skey, {})
        seen_ids: set[str] = set(prev.get("seen_ids", set()))
        correct_count = int(prev.get("correct_count", 0))
        total_count = int(prev.get("total_count", 0))

        riddle = _pick_emoji_riddle(seen_ids)
        if not riddle:
            await query.answer("⚠️ لا توجد ألغاز إيموجي حالياً.", show_alert=True)
            return

        seen_ids.add(riddle["id"])
        indexed = list(enumerate(riddle["options"]))
        random.shuffle(indexed)
        shuffled_options = [opt for _, opt in indexed]
        correct_idx = next(
            new_i for new_i, (orig_i, _) in enumerate(indexed) if orig_i == riddle["correct"]
        )

        emoji_sessions[skey] = {
            "riddle": riddle,
            "options": shuffled_options,
            "correct": correct_idx,
            "answered": False,
            "seen_ids": seen_ids,
            "correct_count": correct_count,
            "total_count": total_count,
            "updated_at": time.monotonic(),
        }

        await query.answer()
        await _safe_edit_message(
            query,
            _format_emoji_question_text(riddle, shuffled_options),
            _build_emoji_question_keyboard(len(shuffled_options)),
        )
        return

    if action == "ans" and len(parts) == 4:
        session = emoji_sessions.get(skey)
        if not session:
            await query.answer(
                "⌛ انتهت الجلسة. اضغط على لغز جديد أو اكتب ألعاب!", show_alert=True
            )
            return
        if session.get("answered"):
            await query.answer("ℹ️ تم تصحيح هذا اللغز بالفعل!")
            return
        try:
            chosen_idx = int(parts[3])
        except ValueError:
            await query.answer()
            return

        options: list[str] = session["options"]
        if not (0 <= chosen_idx < len(options)):
            await query.answer()
            return

        riddle: EmojiRiddle = session["riddle"]
        correct_idx: int = session["correct"]
        is_correct = chosen_idx == correct_idx

        session["answered"] = True
        session["total_count"] = int(session.get("total_count", 0)) + 1
        if is_correct:
            session["correct_count"] = int(session.get("correct_count", 0)) + 1
        session["updated_at"] = time.monotonic()

        reaction = (
            random.choice(PRAISE_MESSAGES)
            if is_correct
            else random.choice(ROAST_MESSAGES)
        )
        status = (
            f"✅ <b>صحيح!</b> {reaction}"
            if is_correct
            else f"❌ <b>خطأ!</b> {reaction}"
        )
        result_text = (
            f"🧩 <b>خمن المرض بالإيموجي</b>\n"
            f"<blockquote>{riddle['emojis']}</blockquote>\n\n"
            f"{status}\n\n"
            f"✔️ <b>الإجابة الصحيحة:</b> <b>{_letter_for_index(correct_idx)}.</b> "
            f"{html.escape(options[correct_idx])}\n"
            f"💡 <b>الشرح:</b> {html.escape(riddle['explanation'])}\n\n"
            f"📊 <b>رصيدك:</b> {session['correct_count']}/{session['total_count']}"
        )
        await query.answer("✅ صحيح!" if is_correct else "❌ خطأ!")
        await _safe_edit_message(query, result_text, _build_emoji_result_keyboard())
        return

    await query.answer()


async def _handle_battle_callback(
    query: Any,
    parts: list[str],
    chat_id: int,
    user: Any,
    message_id: int,
) -> None:
    action = parts[2]
    user_id = user.id

    if action == "menu":
        await query.answer()
        await _safe_edit_message(
            query, _build_battle_menu_text(), _build_battle_menu_keyboard()
        )
        return

    if action == "board":
        board_text = (
            "🏆 <b>ترتيب الخباشين — تحدي السرعة الجماعي</b>\n\n"
            f"<blockquote>{_format_leaderboard_lines(chat_id, limit=10)}</blockquote>\n\n"
            "جاهزين للجولة الجاية؟ ⚡"
        )
        await query.answer()
        await _safe_edit_message(query, board_text, _build_battle_menu_keyboard())
        return

    if action == "start" and len(parts) == 4:
        mode = parts[3]
        if mode not in ("med", "gen"):
            await query.answer("⚠️ نوع تحدي غير صالح.", show_alert=True)
            return

        qdata = _pick_battle_question(chat_id, mode)
        if not qdata:
            await query.answer("⚠️ لا توجد أسئلة متوفرة حالياً.", show_alert=True)
            return

        now = time.monotonic()
        battle_rounds[(chat_id, message_id)] = {
            "mode": mode,
            "badge": qdata["badge"],
            "question": qdata["question"],
            "options": qdata["options"],
            "correct": qdata["correct"],
            "explanation": qdata["explanation"],
            "winner_id": None,
            "wrong_users": set(),
            "started_at": now,
            "updated_at": now,
        }

        option_lines = [
            f"<b>{_letter_for_index(i)}.</b> {html.escape(opt)}"
            for i, opt in enumerate(qdata["options"])
        ]
        q_text = (
            f"⚡ <b>تحدي السرعة الجماعي!</b> | {html.escape(qdata['badge'])}\n"
            "<i>أول واحد يجاوب صح يربح +1 نقطة في 🏆 ترتيب الخباشين!</i>\n\n"
            f"❓ <b>{html.escape(qdata['question'])}</b>\n\n"
            + "\n".join(option_lines)
        )
        await query.answer("⚡ انطلق التحدي!")
        await _safe_edit_message(
            query, q_text, _build_battle_question_keyboard(len(qdata["options"]))
        )
        return

    if action == "ans" and len(parts) == 4:
        rkey = (chat_id, message_id)
        round_state = battle_rounds.get(rkey)
        if not round_state:
            await query.answer(
                "⌛ انتهت هاد الجولة! اضغط على جولة جديدة.", show_alert=True
            )
            return

        if round_state.get("winner_id") is not None:
            await query.answer(
                "⚡ سبقوك ليها! اضغط «جولة جديدة» باش تتحدى.", show_alert=True
            )
            return

        wrong_users: set[int] = round_state["wrong_users"]
        if user_id in wrong_users:
            await query.answer(
                "❌ خلاص جربت وغلّطت في هاد الجولة! استنى السؤال الجاي 👓⚡️",
                show_alert=True,
            )
            return

        try:
            chosen_idx = int(parts[3])
        except ValueError:
            await query.answer()
            return

        options: list[str] = round_state["options"]
        if not (0 <= chosen_idx < len(options)):
            await query.answer()
            return

        if chosen_idx != round_state["correct"]:
            wrong_users.add(user_id)
            round_state["updated_at"] = time.monotonic()
            await query.answer(
                "❌ خطأ! راحت عليك هاد الجولة — استنى السؤال الجاي 📉",
                show_alert=True,
            )
            return

        # First correct tap wins the round!
        round_state["winner_id"] = user_id
        elapsed = max(0.1, round(time.monotonic() - round_state["started_at"], 1))
        round_state["updated_at"] = time.monotonic()

        winner_name = getattr(user, "first_name", None) or "بطل"
        chat_board = battle_leaderboard.setdefault(chat_id, {})
        entry = chat_board.get(user_id, {"name": winner_name, "points": 0})
        entry["name"] = winner_name
        entry["points"] = int(entry.get("points", 0)) + 1
        chat_board[user_id] = entry

        winner_mention = f'<a href="tg://user?id={user_id}">{html.escape(winner_name)}</a>'
        correct_idx = round_state["correct"]
        praise = random.choice(PRAISE_MESSAGES)

        win_text = (
            f"⚡ <b>انتهت الجولة!</b> | {html.escape(round_state['badge'])}\n\n"
            f"🏆 <b>بطل الجولة:</b> {winner_mention} (⏱️ <code>{elapsed}s</code>)\n"
            f"💬 {praise}\n\n"
            f"❓ {html.escape(round_state['question'])}\n"
            f"✔️ <b>الإجابة الصحيحة:</b> <b>{_letter_for_index(correct_idx)}.</b> "
            f"{html.escape(options[correct_idx])}\n"
            f"💡 <b>الشرح:</b> {html.escape(round_state['explanation'])}\n\n"
            f"<blockquote><b>🏆 ترتيب الخباشين (Top 5):</b>\n"
            f"{_format_leaderboard_lines(chat_id, limit=5)}</blockquote>"
        )
        await query.answer("🏆 مبروك! أنت الأسرع (+1 نقطة)!")
        await _safe_edit_message(
            query, win_text, _build_battle_result_keyboard(round_state["mode"])
        )
        return

    await query.answer()


def register_game_handlers(application: Application) -> None:
    """Register /games command and inline-keyboard callback handlers on the PTB application."""
    application.add_handler(CommandHandler("games", games_command))
    application.add_handler(
        CallbackQueryHandler(
            handle_game_callback, pattern=r"^game:(?:med|roast|emoji|battle):"
        )
    )
