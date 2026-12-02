"""Bilingual (FR / EN) Medical Emoji Riddles for 3aldjia Bot."""

from typing import TypedDict


class LocalizedEmoji(TypedDict):
    hint: str
    options: list[str]
    explanation: str


class EmojiRiddle(TypedDict):
    id: str
    emojis: str
    fr: LocalizedEmoji
    en: LocalizedEmoji
    correct: int  # 0-based index into options


EMOJI_RIDDLES: list[EmojiRiddle] = [
    {
        "id": "em_1",
        "emojis": "🩸 ➕ 🍬 ➕ 💉",
        "fr": {
            "hint": "Endocrinologie / Métabolisme",
            "options": ["Diabète sucré", "Anémie ferriprive", "Hyperthyroïdie", "Goutte"],
            "explanation": "Hyperglycémie chronique (sucre dans le sang) nécessitant parfois de l'insuline.",
        },
        "en": {
            "hint": "Endocrinology / Metabolism",
            "options": ["Diabetes mellitus", "Iron-deficiency anemia", "Hyperthyroidism", "Gout"],
            "explanation": "Chronic hyperglycemia (high blood sugar) that may require insulin therapy.",
        },
        "correct": 0,
    },
    {
        "id": "em_2",
        "emojis": "🧠 ➕ ⚡ ➕ 🫨",
        "fr": {
            "hint": "Neurologie",
            "options": ["Migraine", "Épilepsie", "Maladie d'Alzheimer", "Vertige positionnel"],
            "explanation": "Décharges électriques neuronales paroxystiques entraînant des crises convulsives.",
        },
        "en": {
            "hint": "Neurology",
            "options": ["Migraine", "Epilepsy", "Alzheimer's disease", "Positional vertigo"],
            "explanation": "Recurrent unprovoked electrical discharges in the brain causing seizures.",
        },
        "correct": 1,
    },
    {
        "id": "em_3",
        "emojis": "🫁 ➕ 💨 ➕ 😮‍💨 ➕ 🌸",
        "fr": {
            "hint": "Pneumologie",
            "options": ["Pneumothorax", "Tuberculose", "Asthme allergique", "Embolie pulmonaire"],
            "explanation": "Bronchospasme réversible souvent déclenché par les allergènes (pollens, acariens).",
        },
        "en": {
            "hint": "Pulmonology",
            "options": ["Pneumothorax", "Tuberculosis", "Allergic asthma", "Pulmonary embolism"],
            "explanation": "Reversible airway bronchospasm frequently triggered by allergens such as pollen.",
        },
        "correct": 2,
    },
    {
        "id": "em_4",
        "emojis": "❤️ ➕ 🧱 ➕ 💥 ➕ 🚑",
        "fr": {
            "hint": "Cardiologie / UMC",
            "options": [
                "Infarctus du myocarde (IDM)",
                "Péricardite bénigne",
                "Varices des membres inférieurs",
                "Bradycardie sinusale",
            ],
            "explanation": "Occlusion aiguë d'une artère coronaire provoquant une nécrose myocardique urgente.",
        },
        "en": {
            "hint": "Cardiology / Emergency",
            "options": [
                "Myocardial infarction (Heart Attack)",
                "Benign pericarditis",
                "Varicose veins",
                "Sinus bradycardia",
            ],
            "explanation": "Acute coronary artery occlusion causing emergency myocardial necrosis.",
        },
        "correct": 0,
    },
    {
        "id": "em_5",
        "emojis": "🦴 ➕ 💥 ➕ 🩻",
        "fr": {
            "hint": "Orthopédie / Traumatologie",
            "options": ["Arthrose", "Fracture osseuse", "Tendinite", "Scoliose"],
            "explanation": "Solution de continuité osseuse confirmée par la radiographie.",
        },
        "en": {
            "hint": "Orthopedics / Trauma",
            "options": ["Osteoarthritis", "Bone fracture", "Tendinitis", "Scoliosis"],
            "explanation": "Disruption of bone continuity confirmed on X-ray imaging.",
        },
        "correct": 1,
    },
    {
        "id": "em_6",
        "emojis": "🦟 ➕ 🌡️ ➕ 🥶 ➕ 🩸",
        "fr": {
            "hint": "Parasitologie / Infectieux",
            "options": ["Paludisme", "Kyste hydatique", "Tétanos", "Rage"],
            "explanation": "Transmis par l'anophèle femelle : accès fébriles avec frissons intenses et hémolyse.",
        },
        "en": {
            "hint": "Parasitology / Infectious Diseases",
            "options": ["Malaria", "Hydatid cyst", "Tetanus", "Rabies"],
            "explanation": "Transmitted by female Anopheles mosquitoes, causing cyclic fevers, chills, and hemolysis.",
        },
        "correct": 0,
    },
    {
        "id": "em_7",
        "emojis": "👁️ ➕ 🌫️ ➕ 👴",
        "fr": {
            "hint": "Ophtalmologie",
            "options": ["Conjonctivite", "Cataracte", "Daltonisme", "Chalazion"],
            "explanation": "Opacification progressive du cristallin donnant une vision floue, surtout chez le sujet âgé.",
        },
        "en": {
            "hint": "Ophthalmology",
            "options": ["Conjunctivitis", "Cataract", "Color blindness", "Chalazion"],
            "explanation": "Progressive clouding of the eye's lens causing blurred vision, most common in older adults.",
        },
        "correct": 1,
    },
    {
        "id": "em_8",
        "emojis": "🫘 ➕ 🪨 ➕ ⚡",
        "fr": {
            "hint": "Urologie / Néphrologie",
            "options": [
                "Syndrome néphrotique",
                "Colique néphrétique (Calcul rénal)",
                "Glomérulonéphrite",
                "Cystite simple",
            ],
            "explanation": "Douleur lombaire aiguë très intense liée à la migration d'un calcul dans les voies urinaires.",
        },
        "en": {
            "hint": "Urology / Nephrology",
            "options": [
                "Nephrotic syndrome",
                "Renal colic (Kidney stone)",
                "Glomerulonephritis",
                "Uncomplicated cystitis",
            ],
            "explanation": "Severe flank pain caused by a kidney stone obstructing or migrating through the urinary tract.",
        },
        "correct": 1,
    },
    {
        "id": "em_9",
        "emojis": "🟡 ➕ 👀 ➕ 🍺",
        "fr": {
            "hint": "Gastro-Entérologie / Hépatologie",
            "options": ["Ictère (Jaunisse)", "Ulcère duodénal", "Appendicite", "Reflux gastro-œsophagien"],
            "explanation": "Coloration jaune des conjonctives et de la peau due à l'accumulation de bilirubine.",
        },
        "en": {
            "hint": "Gastroenterology / Hepatology",
            "options": ["Jaundice (Icterus)", "Duodenal ulcer", "Appendicitis", "GERD"],
            "explanation": "Yellowing of the sclera and skin due to elevated serum bilirubin.",
        },
        "correct": 0,
    },
    {
        "id": "em_10",
        "emojis": "🧠 ➕ 🩸 ➕ ⏱️",
        "fr": {
            "hint": "Neurologie / UMC",
            "options": ["AVC (Accident Vasculaire Cérébral)", "Parkinson", "Sclérose en plaques", "Céphalée de tension"],
            "explanation": "Accident vasculaire cérébral : chaque minute compte ('Time is Brain') !",
        },
        "en": {
            "hint": "Neurology / Emergency",
            "options": ["Stroke (CVA)", "Parkinson's disease", "Multiple sclerosis", "Tension headache"],
            "explanation": "Cerebrovascular accident — rapid recognition and treatment are critical ('Time is Brain').",
        },
        "correct": 0,
    },
    {
        "id": "em_11",
        "emojis": "🐝 ➕ 🫁 ➕ 💉 ➕ 🚨",
        "fr": {
            "hint": "UMC / Immunologie",
            "options": ["Choc anaphylactique", "Érysipèle", "Psoriasis", "Urticaire chronique simple"],
            "explanation": "Réaction allergique systémique grave traitée en urgence par adrénaline intramusculaire.",
        },
        "en": {
            "hint": "Emergency / Immunology",
            "options": ["Anaphylactic shock", "Erysipelas", "Psoriasis", "Simple chronic urticaria"],
            "explanation": "Life-threatening systemic allergic reaction treated urgently with IM epinephrine.",
        },
        "correct": 0,
    },
    {
        "id": "em_12",
        "emojis": "🩸 ➕ ⬇️ ➕ 😴 ➕ 🥩",
        "fr": {
            "hint": "Hématologie",
            "options": ["Polyglobulie", "Anémie ferriprive", "Leucémie aiguë", "Hémophilie"],
            "explanation": "Baisse de l'hémoglobine par carence en fer entraînant pâleur et asthénie.",
        },
        "en": {
            "hint": "Hematology",
            "options": ["Polycythemia", "Iron-deficiency anemia", "Acute leukemia", "Hemophilia"],
            "explanation": "Low hemoglobin due to depleted iron stores causing fatigue and pallor.",
        },
        "correct": 1,
    },
    {
        "id": "em_13",
        "emojis": "👂 ➕ 🔥 ➕ 👶 ➕ 🌡️",
        "fr": {
            "hint": "ORL / Pédiatrie",
            "options": ["Otite moyenne aiguë (OMA)", "Sinusite frontale", "Angine virale", "Presbyacousie"],
            "explanation": "Inflammation aiguë de l'oreille moyenne très fréquente chez le jeune enfant avec fièvre et otalgie.",
        },
        "en": {
            "hint": "ENT / Pediatrics",
            "options": ["Acute otitis media (AOM)", "Frontal sinusitis", "Viral pharyngitis", "Presbycusis"],
            "explanation": "Acute middle ear infection very common in young children with fever and ear pain.",
        },
        "correct": 0,
    },
    {
        "id": "em_14",
        "emojis": "🧠 ➕ 🤕 ➕ 💡❌ ➕ 🔊❌",
        "fr": {
            "hint": "Neurologie",
            "options": ["Migraine", "Vertige de Ménière", "Névralgie faciale", "Hydrocéphalie"],
            "explanation": "Céphalée pulsatile souvent unilatérale accompagnée de photophobie et phonophobie.",
        },
        "en": {
            "hint": "Neurology",
            "options": ["Migraine", "Ménière's disease", "Trigeminal neuralgia", "Hydrocephalus"],
            "explanation": "Throbbing, often unilateral headache accompanied by photophobia and phonophobia.",
        },
        "correct": 0,
    },
    {
        "id": "em_15",
        "emojis": "🫁 ➕ 🎈❌ ➕ 💨",
        "fr": {
            "hint": "Pneumologie / Radiologie",
            "options": ["Pneumothorax", "Bronchite aiguë", "Œdème aigu du poumon", "Grippe saisonnière"],
            "explanation": "Présence d'air dans la cavité pleurale entraînant l'affaissement du poumon.",
        },
        "en": {
            "hint": "Pulmonology / Radiology",
            "options": ["Pneumothorax", "Acute bronchitis", "Acute pulmonary edema", "Seasonal influenza"],
            "explanation": "Air entering the pleural space causing partial or complete lung collapse.",
        },
        "correct": 0,
    },
    {
        "id": "em_16",
        "emojis": "🛌 ➕ 👀 ➕ 🌙 ➕ 3️⃣AM",
        "fr": {
            "hint": "Psychiatrie / Neurologie",
            "options": ["Narcolepsie", "Insomnie", "Somnambulisme", "Apnée du sommeil"],
            "explanation": "Difficulté d'endormissement ou de maintien du sommeil (maladie officielle avant les examens !).",
        },
        "en": {
            "hint": "Psychiatry / Neurology",
            "options": ["Narcolepsy", "Insomnia", "Sleepwalking", "Sleep apnea"],
            "explanation": "Difficulty falling or staying asleep (every student's nemesis before exam week!).",
        },
        "correct": 1,
    },
    {
        "id": "em_17",
        "emojis": "🧂 ➕ ❤️ ➕ ⬆️ ➕ 🩺",
        "fr": {
            "hint": "Cardiologie",
            "options": ["Hypotension orthostatique", "Hypertension artérielle (HTA)", "Péricardite", "Endocardite"],
            "explanation": "Élévation chronique de la pression artérielle ≥ 140/90 mmHg, favorisée par l'excès de sel.",
        },
        "en": {
            "hint": "Cardiology",
            "options": ["Orthostatic hypotension", "Hypertension (High BP)", "Pericarditis", "Endocarditis"],
            "explanation": "Persistently elevated blood pressure ≥ 140/90 mmHg, aggravated by high sodium intake.",
        },
        "correct": 1,
    },
    {
        "id": "em_18",
        "emojis": "🦠 ➕ 🫁 ➕ 🗣️🩸 ➕ 🌙💦",
        "fr": {
            "hint": "Pneumo-Phtisiologie",
            "options": ["Tuberculose pulmonaire (TB)", "Asthme", "Rhinite allergique", "Angine"],
            "explanation": "Toux chronique, hémoptysie, sueurs nocturnes et amaigrissement évoquent la tuberculose.",
        },
        "en": {
            "hint": "Pulmonology / Infectious Diseases",
            "options": ["Pulmonary tuberculosis (TB)", "Asthma", "Allergic rhinitis", "Tonsillitis"],
            "explanation": "Chronic cough, hemoptysis, night sweats, and weight loss classically suggest pulmonary TB.",
        },
        "correct": 0,
    },
]
