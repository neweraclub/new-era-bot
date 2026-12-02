"""Data bank for Medical Emoji Riddles and Group Speed Battle (General Culture)."""

from typing import TypedDict


class EmojiRiddle(TypedDict):
    id: str
    emojis: str
    hint: str
    options: list[str]
    correct: int  # 0-based index into options
    explanation: str


class BattleQuestion(TypedDict):
    id: str
    question: str
    options: list[str]
    correct: int  # 0-based index into options
    explanation: str


EMOJI_RIDDLES: list[EmojiRiddle] = [
    {
        "id": "em_1",
        "emojis": "🩸 ➕ 🍬 ➕ 💉",
        "hint": "Endocrinologie / Métabolisme",
        "options": [
            "Diabète sucré (Diabetes)",
            "Anémie ferriprive",
            "Hyperthyroïdie",
            "Goutte",
        ],
        "correct": 0,
        "explanation": "Hyperglycémie chronique (sucre dans le sang) nécessitant parfois de l'insuline.",
    },
    {
        "id": "em_2",
        "emojis": "🧠 ➕ ⚡ ➕ 🫨",
        "hint": "Neurologie",
        "options": [
            "Migraine",
            "Épilepsie (Epilepsy)",
            "Maladie d'Alzheimer",
            "Vertige positionnel",
        ],
        "correct": 1,
        "explanation": "Décharges électriques neuronales paroxystiques entraînant des crises convulsives.",
    },
    {
        "id": "em_3",
        "emojis": "🫁 ➕ 💨 ➕ 😮‍💨 ➕ 🌸",
        "hint": "Pneumologie",
        "options": [
            "Pneumothorax",
            "Tuberculose",
            "Asthme allergique (Asthma)",
            "Embolie pulmonaire",
        ],
        "correct": 2,
        "explanation": "Bronchospasme réversible souvent déclenché par les allergènes (pollens, acariens).",
    },
    {
        "id": "em_4",
        "emojis": "❤️ ➕ 🧱 ➕ 💥 ➕ 🚑",
        "hint": "Cardiologie / UMC",
        "options": [
            "Infarctus du myocarde (IDM / Heart Attack)",
            "Péricardite bénigne",
            "Varices des membres inférieurs",
            "Bradycardie sinusale",
        ],
        "correct": 0,
        "explanation": "Occlusion aiguë d'une artère coronaire provoquant une nécrose myocardique urgente.",
    },
    {
        "id": "em_5",
        "emojis": "🦴 ➕ 💥 ➕ 🩻",
        "hint": "Orthopédie / Traumatologie",
        "options": [
            "Arthrose",
            "Fracture osseuse",
            "Tendinite",
            "Scoliose",
        ],
        "correct": 1,
        "explanation": "Solution de continuité osseuse confirmée par la radiographie.",
    },
    {
        "id": "em_6",
        "emojis": "🦟 ➕ 🌡️ ➕ 🥶 ➕ 🩸",
        "hint": "Parasitologie / Infectieux",
        "options": [
            "Paludisme (Malaria)",
            "Kyste hydatique",
            "Tétanos",
            "Rage",
        ],
        "correct": 0,
        "explanation": "Transmis par l'anophèle femelle : accès fébriles avec frissons intenses et hémolyse.",
    },
    {
        "id": "em_7",
        "emojis": "👁️ ➕ 🌫️ ➕ 👴",
        "hint": "Ophtalmologie",
        "options": [
            "Conjonctivite",
            "Cataracte (Cataract)",
            "Daltonisme",
            "Chalazion",
        ],
        "correct": 1,
        "explanation": "Opacification progressive du cristallin donnant une vision floue, surtout chez le sujet âgé.",
    },
    {
        "id": "em_8",
        "emojis": "🫘 ➕ 🪨 ➕ ⚡",
        "hint": "Urologie / Néphrologie",
        "options": [
            "Syndrome néphrotique",
            "Colique néphrétique (Calcul rénal)",
            "Glomérulonéphrite",
            "Cystite simple",
        ],
        "correct": 1,
        "explanation": "Douleur lombaire aiguë très intense liée à la migration d'un calcul dans les voies urinaires.",
    },
    {
        "id": "em_9",
        "emojis": "🟡 ➕ 👀 ➕ 🍺",
        "hint": "Gastro-Entérologie / Hépatologie",
        "options": [
            "Ictère / Jaunisse (Jaundice)",
            "Ulcère duodénal",
            "Appendicite",
            "Reflux gastro-œsophagien",
        ],
        "correct": 0,
        "explanation": "Coloration jaune des conjonctives et de la peau due à l'accumulation de bilirubine.",
    },
    {
        "id": "em_10",
        "emojis": "🧠 ➕ 🩸 ➕ ⏱️",
        "hint": "Neurologie / UMC",
        "options": [
            "AVC (Stroke)",
            "Parkinson",
            "Sclérose en plaques",
            "Céphalée de tension",
        ],
        "correct": 0,
        "explanation": "Accident vasculaire cérébral : chaque minute compte ('Time is Brain') !",
    },
    {
        "id": "em_11",
        "emojis": "🐝 ➕ 🫁 ➕ 💉 ➕ 🚨",
        "hint": "UMC / Immunologie",
        "options": [
            "Choc anaphylactique",
            "Érysipèle",
            "Psoriasis",
            "Urticaire chronique simple",
        ],
        "correct": 0,
        "explanation": "Réaction allergique systémique grave traitée en urgence par adrénaline intramusculaire.",
    },
    {
        "id": "em_12",
        "emojis": "🩸 ➕ ⬇️ ➕ 😴 ➕ 🥩",
        "hint": "Hématologie",
        "options": [
            "Polyglobulie",
            "Anémie ferriprive (Iron-Deficiency Anemia)",
            "Leucémie aiguë",
            "Hémophilie",
        ],
        "correct": 1,
        "explanation": "Baisse de l'hémoglobine par carence en fer entraînant pâleur et asthénie.",
    },
    {
        "id": "em_13",
        "emojis": "👂 ➕ 🔥 ➕ 👶 ➕ 🌡️",
        "hint": "ORL / Pédiatrie",
        "options": [
            "Otite moyenne aiguë (OMA)",
            "Sinusite frontale",
            "Angine virale",
            "Presbyacousie",
        ],
        "correct": 0,
        "explanation": "Inflammation aiguë de l'oreille moyenne très fréquente chez le jeune enfant avec fièvre et otalgie.",
    },
    {
        "id": "em_14",
        "emojis": "🧠 ➕ 🤕 ➕ 💡❌ ➕ 🔊❌",
        "hint": "Neurologie",
        "options": [
            "Migraine",
            "Vertige de Ménière",
            "Névralgie faciale",
            "Hydrocéphalie",
        ],
        "correct": 0,
        "explanation": "Céphalée pulsatile souvent unilatérale accompagnée de photophobie et phonophobie.",
    },
    {
        "id": "em_15",
        "emojis": "🫁 ➕ 🎈❌ ➕ 💨",
        "hint": "Pneumologie / Radiologie",
        "options": [
            "Pneumothorax",
            "Bronchite aiguë",
            "Œdème aigu du poumon",
            "Grippe saisonnière",
        ],
        "correct": 0,
        "explanation": "Présence d'air dans la cavité pleurale entraînant l'affaissement du poumon.",
    },
    {
        "id": "em_16",
        "emojis": "🛌 ➕ 👀 ➕ 🌙 ➕ 3️⃣AM",
        "hint": "Psychiatrie / Neurologie",
        "options": [
            "Narcolepsie",
            "Insomnie (Insomnia)",
            "Somnambulisme",
            "Apnée du sommeil",
        ],
        "correct": 1,
        "explanation": "Difficulté d'endormissement ou de maintien du sommeil (maladie officielle des étudiants avant les examens !).",
    },
    {
        "id": "em_17",
        "emojis": "🧂 ➕ ❤️ ➕ ⬆️ ➕ 🩺",
        "hint": "Cardiologie",
        "options": [
            "Hypotension orthostatique",
            "Hypertension artérielle (HTA)",
            "Péricardite",
            "Endocardite",
        ],
        "correct": 1,
        "explanation": "Élévation chronique de la pression artérielle ≥ 140/90 mmHg, favorisée par l'excès de sel.",
    },
    {
        "id": "em_18",
        "emojis": "🦠 ➕ 🫁 ➕ 🗣️🩸 ➕ 🌙💦",
        "hint": "Pneumo-Phtisiologie",
        "options": [
            "Tuberculose pulmonaire (TB)",
            "Asthme",
            "Rhinite allergique",
            "Angine",
        ],
        "correct": 0,
        "explanation": "Toux chronique, hémoptysie, sueurs nocturnes et amaigrissement évoquent la tuberculose (BK).",
    },
]

GENERAL_BATTLE_QUESTIONS: list[BattleQuestion] = [
    {
        "id": "gen_1",
        "question": "كم عدد الولايات في الجزائر حالياً؟",
        "options": ["48 ولاية", "54 ولاية", "58 ولاية", "62 ولاية"],
        "correct": 2,
        "explanation": "تضم الجزائر 58 ولاية منذ التقسيم الإداري لسنة 2019.",
    },
    {
        "id": "gen_2",
        "question": "ما هو أكبر عضو في جسم الإنسان من حيث المساحة؟",
        "options": ["الكبد", "الجلد", "الرئتان", "الأمعاء الدقيقة"],
        "correct": 1,
        "explanation": "الجلد هو أكبر عضو في جسم الإنسان ويمثل خط الدفاع الأول.",
    },
    {
        "id": "gen_3",
        "question": "ما هي عاصمة اليابان؟",
        "options": ["كيوتو", "أوساكا", "طوكيو", "سيول"],
        "correct": 2,
        "explanation": "طوكيو هي عاصمة اليابان وأكبر تجمع حضري في العالم.",
    },
    {
        "id": "gen_4",
        "question": "ما هو الرمز الكيميائي لعنصر الذهب؟",
        "options": ["Ag", "Au", "Gd", "Fe"],
        "correct": 1,
        "explanation": "Au مشتق من الكلمة اللاتينية Aurum (الذهب)، بينما Ag للفضة.",
    },
    {
        "id": "gen_5",
        "question": "من هو العالم المسلم الملقب بـ «الشيخ الرئيس» ومؤلف كتاب «القانون في الطب»؟",
        "options": ["الرازي", "ابن سينا", "ابن النفيس", "الزهراوي"],
        "correct": 1,
        "explanation": "ابن سينا ألّف «القانون في الطب» الذي دُرّس في جامعات أوروبا لقرون.",
    },
    {
        "id": "gen_6",
        "question": "من اكتشف الدورة الدموية الصغرى (الرئوية)؟",
        "options": ["ابن النفيس", "لويس باستور", "ألكسندر فليمنغ", "إدوارد جينر"],
        "correct": 0,
        "explanation": "العالم المسلم ابن النفيس وصف الدورة الدموية الصغرى في القرن الثالث عشر.",
    },
    {
        "id": "gen_7",
        "question": "ما هو الكوكب الأقرب إلى الشمس في المجموعة الشمسية؟",
        "options": ["الزهرة", "عطارد", "المريخ", "الأرض"],
        "correct": 1,
        "explanation": "عطارد (Mercury) هو أقرب كوكب للشمس وأصغر كواكب المجموعة الشمسية.",
    },
    {
        "id": "gen_8",
        "question": "ما هي أكبر صحراء حارة في العالم؟",
        "options": ["صحراء غوبي", "الربع الخالي", "الصحراء الكبرى", "صحراء كالاهاري"],
        "correct": 2,
        "explanation": "الصحراء الكبرى في شمال إفريقيا هي أكبر صحراء حارة في العالم.",
    },
    {
        "id": "gen_9",
        "question": "من اكتشف البنسلين (أول مضاد حيوي) عام 1928؟",
        "options": ["ألكسندر فليمنغ", "روبرت كوخ", "ماري كوري", "غريغور مندل"],
        "correct": 0,
        "explanation": "اكتشف ألكسندر فليمنغ البنسلين سنة 1928 مما أحدث ثورة في الطب الحديث.",
    },
    {
        "id": "gen_10",
        "question": "كم عدد عظام جسم الإنسان البالغ تقريباً؟",
        "options": ["186 عظمة", "206 عظمة", "256 عظمة", "300 عظمة"],
        "correct": 1,
        "explanation": "يحتوي جسم الإنسان البالغ على 206 عظام (بينما يولد الرضيع بحوالي 270 تلتحم لاحقاً).",
    },
    {
        "id": "gen_11",
        "question": "ما هي فصيلة الدم التي تُعرف بـ «المتبرع العام» لكريات الدم الحمراء؟",
        "options": ["AB+", "O-", "A+", "O+"],
        "correct": 1,
        "explanation": "فصيلة O- لا تحتوي على مستضدات A أو B أو Rh على سطح الكريات الحمراء.",
    },
    {
        "id": "gen_12",
        "question": "في أي قارة تقع سلسلة جبال الأنديز؟",
        "options": ["آسيا", "أوروبا", "أمريكا الجنوبية", "إفريقيا"],
        "correct": 2,
        "explanation": "جبال الأنديز تمتد على الساحل الغربي لأمريكا الجنوبية وهي أطول سلسلة جبلية قارية.",
    },
    {
        "id": "gen_13",
        "question": "ما هو الغاز الأكثر وفرة في الغلاف الجوي للأرض؟",
        "options": ["الأكسجين", "ثاني أكسيد الكربون", "النيتروجين (الآزوت)", "الأرغون"],
        "correct": 2,
        "explanation": "يشكل النيتروجين حوالي 78% من الغلاف الجوي، بينما يشكل الأكسجين حوالي 21%.",
    },
    {
        "id": "gen_14",
        "question": "أي فيتامين يُنتج في الجلد عند التعرض لأشعة الشمس؟",
        "options": ["فيتامين A", "فيتامين C", "فيتامين D", "فيتامين K"],
        "correct": 2,
        "explanation": "تساعد الأشعة فوق البنفسجية (UVB) على تصنيع فيتامين D في الجلد.",
    },
    {
        "id": "gen_15",
        "question": "ما هو أطول نهر في قارة إفريقيا؟",
        "options": ["نهر الكونغو", "نهر النيل", "نهر النيجر", "نهر الزمبيزي"],
        "correct": 1,
        "explanation": "نهر النيل هو أطول نهر في إفريقيا (حوالي 6650 كم).",
    },
    {
        "id": "gen_16",
        "question": "ما هي وحدة قياس التردد في الفيزياء؟",
        "options": ["الأوم", "الهرتز (Hz)", "الواط", "الجول"],
        "correct": 1,
        "explanation": "الهرتز (Hz) يقيس عدد الدورات في الثانية الواحدة.",
    },
]
