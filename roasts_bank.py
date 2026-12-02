"""Personalized Algerian Darja Roast Bank for 3aldjia Bot.

How to add a new member's 10 custom roasts:
Add a new entry to USER_ROAST_PROFILES with any combination of:
- "user_ids": list of Telegram numeric user IDs (most reliable)
- "usernames": list of Telegram @usernames (lowercase, without '@')
- "name_keywords": optional lowercase substrings matched against full_name
- "display_name": friendly name shown in the header (optional)
- "roasts": list of 10 harmless, personalized Algerian Darja roasts
"""

from typing import Optional, TypedDict


class RoastProfile(TypedDict):
    profile_id: str
    display_name: str
    user_ids: list[int]
    usernames: list[str]
    name_keywords: list[str]
    roasts: list[str]


USER_ROAST_PROFILES: list[RoastProfile] = [
    {
        "profile_id": "faress",
        "display_name": "Faress",
        "user_ids": [],  # Add exact Telegram numeric ID here anytime (e.g. 123456789)
        "usernames": ["seb_fares2004"],
        "name_keywords": ["faress", "fares", "sebabkhi"],
        "roasts": [
            "تقرا Master في هندسة البرمجيات وتخدم بـ Clean UI و Formal Specs... بصح كي تكتب رسالة، الكلافيي يطلب النجدة من الأخطاء الإملائية وتستنى البوت يقرا أفكارك من كلمتين! ⌨️💀",
            "السيرة الذاتية تاعك تقول 5 عباد عايشين في راس واحد: مبرمج Next.js، طيار في MSFS، خبير تحقيقات طيران، باحث في الطب، ومعدّل GTA San Andreas... ارسي على بر يا خو! ✈️💻🩺",
            "عايش بين React و Supabase و Google Cloud Labs، بصح كي توصل لتصريف أفعال الإسبانية تخرج الورقة والستيلو كي تاع زمان... تقنية عالية بروح تقليدية! 📝🇪🇸",
            "ما تهدرش مع الذكاء الاصطناعي باش يعاونك، راك تدخللو بنظام «لا لا راك تخلط بينهم، حوس في الإنترنت!» — كل محادثة معاك امتحان تصحيح صارم! 👓📋",
            "ساعة تخدم في Spring Boot و JADE و Ecore، وبعد 10 دقائق تدخل في نظرية عميقة على Attack on Titan ولا Miraculous Ladybug... التناقض في أبهى صوره! 🐞⚔️",
            "ما تقدرش تخلي حتى حاجة كيما خرجت من المصنع: GTA بالمودات، Fortnite بنسخ قديمة، UNO بقوانين خاصة، وحتى بومبة الماء والريلاي ما سلكوش من يديك! 🔧🎮",
            "الناس تتفرج أفلام باش ترتاح، وأنت تتفرج تحقيقات كوارث الطيران وتحفظ رموز المطارات كأنك غدوة رايح تهبط Boeing 737 في الدار! 🛫📺",
            "فاتح 14 مشروع، 6 لابات سحابية، 4 أنميات، 3 ألعاب، ودرس إسبانية في نفس الأسبوع... حتى الـ RAM تاع السيرفر راهي تسخن غير وهي تقرا في قائمتك! 🔥🧠",
            "تبعث «no no its not» وتختفي، وتستنى إجابة دقيقة بالمليمتر من غير ما تشرح... علجية راهي تقولك: ما رانيش قارئة فنجان، اكتب جملة كاملة! ☕👀",
            "تقدر تخلي حاجة تمشي وتفوتها؟ مستحيل! لازم توقف الدنيا كلها باش تصلّح تفصيل صغير ولا رقم موديل غالط... دقة بالمسطرة بصح تعيّي حتى الماشينة! 📏⚡",
        ],
    },
    {
        "profile_id": "mimi_manel",
        "display_name": "Manel",
        "user_ids": [],
        "usernames": ["mimi_manel"],
        "name_keywords": [],
        "roasts": [
            "بعثتي للذكاء الاصطناعي «احكيلي عليّ بصراحة قاسية»، قالك: شكون أنتِ أصلاً؟ ما نعرف عليك والو! 👻📄",
            "دايرة روحك عميلة سرية — لا سجل، لا ذكريات، لا هوايات... حتى الـ AI حار واش يكتبلك وكتبلك 10 مرات «لا توجد معلومات»! 🕵️‍♀️❓",
            "طالبة JSON منظم بـ 10 خانات مفصلة، وكي فتحنا الملف لقيناه أبيض ناصع أكثر من ورقة امتحان واحد ما راجعش! 📝⚪",
            "جاية عند علجية تقوليلها اقصفيني، بصح مخبية كامل شخصيتك في وضع التخفي (Incognito Mode)... واش نقصف، الهواء؟ 🌬️👓",
            "الملف الشخصي تاعك فيه 10 سطور كاملين يقولو «No prior conversation history» — أول مرة نشوف واحد يطلب قصف وهو داير مسح كامل للماضي تاعو! 🗑️😂",
            "الطموح الوحيد المؤكد في ملفك هو «بناء بوت قصف في تيليغرام»... ومن بعد تسكتي وتختفي في الغموض التام! 🤖🌫️",
            "الذكاء الاصطناعي دارلك تحليل شخصية عميق، والنتيجة النهائية كانت: إنسانة تحب التنسيق الصارم وباقي الملف 404 Not Found! 💻🚫",
            "يا ميمي، حتى البوتات عندهم فضول يعرفو واش تحبي واش تكرهي... بصح معاك لازم نجيبو المحقق كونان باش يلقى معلومة وحدة! 🔍🕶️",
            "أسهل قصف وأصعب قصف في نفس الوقت: ما عندك لا أخطاء مسجلة ولا عادات معروفة... يا إما مثالية بزاف، يا إما تمسحي السجل كل ليلة! 🧹👀",
            "كي تجي المرة الجاية عند علجية، جيبي شوية ذكريات مع الـ AI باش نلقاو مادة دسمة... المرة هادي قصفتك غير على الغموض تاعك! 👓⚡️",
        ],
    },
    {
        "profile_id": "drichrakee",
        "display_name": "Dr. Ichrake",
        "user_ids": [],
        "usernames": ["drichrakee"],
        "name_keywords": ["ichrake"],
        "roasts": [
            "تحل 20 QCM وتجيبهم 100% صح، ومباشرة تقول: «ما فهمت والو، نعاود نراجع الكور ولا أعطيني 50 سؤال أصعب؟» — ماكانش حالة وسط عندك يا دكتورة! 🩺📈",
            "تطلب ملخص فيه كلش تاع الـ PDF تاع البروف، كل جدول، كل رسم، بنفس الترتيب... بصح لازم يدخل في صفحتين بالأبيض والأسود! السحر ما يديرهاش! 📄✨",
            "علاقتك مع الملخصات قصة درامية: طويل بزاف تشكي، قصير بزاف تشكي، جا قد قد... تقولي «مليح بصح ديرلي نسخة رابعة أقصر منه»! 😅📚",
            "أنتِ ما تأجليش القراية كيما الناس العاديين — أنتِ تأجلي القراية بأنك تضيعي ساعتين تنظمي في جدول كيفاش تحبسي التأجيل! 🗓️🖊️",
            "تبعثي «يلا ضك ازرب ملخر» باش تجيك إجابة قصيرة، ومن بعد تسقسي «علاه؟ كيفاش؟ وين المصدر؟» حتى تولّي محاضرة جامعية كاملة! ⚡🔍",
            "أخطر عدو ليك في كلية الطب ماشي الـ Anatomie الصعبة... أخطر عدو هو جملة «نزيد غير نراجع هذا الجزء الصغير»! 📏👀",
            "جدول المراجعة تاعك طموح لدرجة يحتاج نهار فيه 36 ساعة: تفهمي كلش، تحفظي كلش، تحلي 50 QCM، وتكملي قبل العشاء! ⏰🔥",
            "رباط صغير في الـ Anatomie تقدر ديريلو تحقيق علمي دولي بالمصادر والأدلة... بصح كي يجي الامتحان تقولي «واش نكمل الدرس الجاي ولا نرجع للقديم؟» 🦴📋",
            "الناس تحتاج منبه باش تنوض الصباح، وأنتِ تحتاجي إشعار مكتوب فيه: «الامتحان راه قريب، حبسي ما تعدلي في الـ Planner وروحي تقراي!» 📓🚨",
            "تجيبي علامة كاملة في تحدي صعيب وبلا ما تحتفلي تقولي: «ساهل بزاف، هاتيلي مستوى مستحيل!» — علجية راهي تقولك: خذي نفس يا دكتورة! 👏👓",
        ],
    },
]

# Fallback general 3aldjia roasts for group members who don't have a personal profile yet.
DEFAULT_ROASTS: list[str] = [
    "داخل تلعب في تيليغرام والكراس راه يبكي عليك في الخزانة... علجية راهي شايفة كلش! 📚👀",
    "ثقتك في روحك عالية بزاف بالنسبة لواحد مازال ما فتحش الكور تاع السمانة اللي فاتت! 👓📉",
    "أنت من النوع اللي يقول «غدوة نبدا نريڤيزي صح» من نهار دخلت للجامعة! 🗓️💀",
    "نشاطك في القروب 10/10، ونشاطك في القراية... خلي البير بغطاه خير! 🤫📏",
    "لو كان التقصار فيه شهادة ماستر، راك ديتها بالـ Mention Très Bien من زمان! 🏆☕",
    "علجية تحترمك، بصح بصراحة: التليفون راه يخدم بيك أكثر ملي راك تخدم بيه! 📱⚡",
]


def find_roast_profile(
    user_id: int,
    username: Optional[str],
    full_name: Optional[str],
) -> Optional[RoastProfile]:
    """Find a member's personalized roast profile by user_id, @username, or name keyword."""
    norm_username = (username or "").strip().lstrip("@").lower()
    norm_name = (full_name or "").strip().lower()

    # 1. Exact numeric user_id match (highest priority)
    for profile in USER_ROAST_PROFILES:
        if user_id in profile["user_ids"]:
            return profile

    # 2. Exact @username match
    if norm_username:
        for profile in USER_ROAST_PROFILES:
            if norm_username in profile["usernames"]:
                return profile

    # 3. Fallback name keyword match
    if norm_name:
        for profile in USER_ROAST_PROFILES:
            if any(kw in norm_name for kw in profile["name_keywords"]):
                return profile

    return None
