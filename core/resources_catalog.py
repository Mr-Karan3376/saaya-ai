"""Curated child-safe coping activities, educational micro-lessons, and official Indian helplines."""

OFFICIAL_HELPLINES = [
    {
        "name": "Child Helpline (CHILDLINE India)",
        "number": "1098",
        "hours": "24x7 Toll-Free (All India)",
        "purpose": "Immediate care, protection, and support for children in distress or unsafe home environments.",
    },
    {
        "name": "National Emergency Response (ERSS)",
        "number": "112",
        "hours": "24x7 Toll-Free",
        "purpose": "Urgent police, ambulance, or emergency rescue assistance.",
    },
    {
        "name": "Tele-MANAS Mental Health Helpline",
        "number": "14416",
        "hours": "24x7 Toll-Free (Multilingual)",
        "purpose": "Free confidential emotional counseling by trained mental health professionals (MoHFW, GoI).",
    },
    {
        "name": "Cyber Crime Helpline",
        "number": "1930",
        "hours": "24x7 Toll-Free",
        "purpose": "Reporting online harassment, bullying, or cyber threats.",
    },
]

COPING_ACTIVITIES = [
    {
        "id": "cope_breath",
        "title": "4-4-4-4 Calm Box Breathing",
        "duration": "2 mins",
        "tags": "anxious worried scared panic heart racing breathing stress tension calm sleep",
        "target_emotions": ["anxious_worried", "scared_unsafe", "overwhelmed_stressed"],
        "steps": [
            "Sit comfortably with your shoulders relaxed.",
            "Breathe in slowly through your nose for 4 seconds.",
            "Hold gently for 4 seconds.",
            "Breathe out softly through your mouth for 4 seconds, then pause 4 seconds.",
        ],
    },
    {
        "id": "cope_grounding",
        "title": "5-4-3-2-1 Safe Grounding",
        "duration": "3 mins",
        "tags": "scared unsafe fighting shouting panic overwhelmed noise home conflict grounding",
        "target_emotions": ["scared_unsafe", "anxious_worried", "overwhelmed_stressed"],
        "steps": [
            "Notice 5 calm things you can see around you.",
            "Touch 4 safe objects near you (a notebook, chair, desk, or sweater).",
            "Listen for 3 gentle or steady sounds.",
            "Name 2 familiar smells and 1 kind thing about yourself.",
        ],
    },
    {
        "id": "cope_kind_letter",
        "title": "Write a Kind Note to Yourself",
        "duration": "4 mins",
        "tags": "sad lonely neglected ignored crying hurt feelings friends alone empty",
        "target_emotions": ["sad_lonely", "calm_hopeful"],
        "steps": [
            "Open your Encrypted Private Journal.",
            "Write 3 sentences as if you were cheering up your best friend.",
            "Remind yourself: difficult home situations are NEVER your fault.",
        ],
    },
    {
        "id": "cope_micro_plan",
        "title": "One-Step Study Reset",
        "duration": "5 mins",
        "tags": "overwhelmed exams homework behind school focus tired frustrated angry study",
        "target_emotions": ["overwhelmed_stressed", "frustrated_angry", "anxious_worried"],
        "steps": [
            "Pick just ONE tiny 5-minute lesson in the Study Recovery Hub.",
            "Ignore the whole syllabus for now—focus only on 3 key bullet points.",
            "Celebrate finishing one small step; small steps build big confidence.",
        ],
    },
    {
        "id": "cope_cooldown",
        "title": "Cool-Down Counting & Stretch",
        "duration": "2 mins",
        "tags": "angry mad frustrated unfair yelling irritated tension fists tight",
        "target_emotions": ["frustrated_angry", "overwhelmed_stressed"],
        "steps": [
            "Clench your fists gently for 5 seconds, then release and feel the warmth.",
            "Roll your shoulders back slowly 5 times.",
            "Count backward slowly from 10 to 1 before deciding your next action.",
        ],
    },
    {
        "id": "cope_gratitude",
        "title": "3 Small Wins Reflection",
        "duration": "3 mins",
        "tags": "calm hopeful happy good proud learning progress routine positive",
        "target_emotions": ["calm_hopeful", "sad_lonely"],
        "steps": [
            "Name 1 thing you learned or tried today.",
            "Name 1 person, teacher, or friend who was kind to you.",
            "Pick 1 small goal you feel excited to try tomorrow.",
        ],
    },
]

STUDY_MICRO_LESSONS = [
    {
        "id": "edu_math_frac",
        "subject": "Mathematics",
        "grade_band": "Grades 5-7",
        "title": "Fractions & Percentages Made Simple (5-Min Catch-Up)",
        "tags": "math fractions percentage basics missed class exam weak numbers division",
        "summary": "A fraction shows equal parts of a whole. Multiply any fraction by 100 to turn it into a percentage—for example, 3/4 = 0.75 = 75%.",
        "key_points": [
            "Top number = Numerator (parts you have); Bottom number = Denominator (total equal parts).",
            "To compare 1/2 and 3/4, rewrite 1/2 as 2/4 — now it is easy to see 3/4 is bigger.",
            "Shortcut: 1/2 = 50%, 1/4 = 25%, 3/4 = 75%, 1/5 = 20%.",
        ],
        "quick_check": {"question": "What is 1/4 written as a percentage?", "options": ["25%", "40%", "14%", "50%"], "correct_index": 0},
    },
    {
        "id": "edu_sci_photo",
        "subject": "Science",
        "grade_band": "Grades 5-7",
        "title": "How Plants Make Food — Photosynthesis Basics",
        "tags": "science biology plants sunlight chlorophyll leaves school homework notes",
        "summary": "Green plants use sunlight, water, and carbon dioxide inside chlorophyll-rich leaves to make glucose (food) and release oxygen.",
        "key_points": [
            "Inputs: Sunlight + Water (roots) + Carbon Dioxide (air via stomata).",
            "Factory: Chlorophyll gives leaves their green color and traps sunlight.",
            "Outputs: Glucose (plant energy) + Oxygen (clean air we breathe).",
        ],
        "quick_check": {"question": "Which gas do plants release during photosynthesis?", "options": ["Oxygen", "Nitrogen", "Smoke", "Argon"], "correct_index": 0},
    },
    {
        "id": "edu_math_lin",
        "subject": "Mathematics",
        "grade_band": "Grades 8-10",
        "title": "Solving Linear Equations Without Stress",
        "tags": "math algebra equations x solve exams board fear class 8 9 10",
        "summary": "Keep an equation balanced like a weighing scale: whatever you add, subtract, multiply, or divide on the left, do the exact same on the right.",
        "key_points": [
            "Example: 2x + 5 = 15 → Subtract 5 from both sides → 2x = 10.",
            "Divide both sides by 2 → x = 5.",
            "Always plug your answer back in: 2(5) + 5 = 15 (Verified!).",
        ],
        "quick_check": {"question": "If 3x - 3 = 12, what is x?", "options": ["5", "3", "4", "9"], "correct_index": 0},
    },
    {
        "id": "edu_eng_para",
        "subject": "English & Study Skills",
        "grade_band": "Grades 8-10",
        "title": "3-Sentence Exam Answer Formula (Even When Tired)",
        "tags": "english writing paragraph exam stress essays memory study focus",
        "summary": "When your mind feels tired before a test, structure every short answer in 3 clear steps: Definition → Example → Why it matters.",
        "key_points": [
            "Sentence 1 (What): Define the core idea in simple words.",
            "Sentence 2 (Example): Give 1 real-life example to prove understanding.",
            "Sentence 3 (Why): State 1 benefit or result—teachers award high clarity marks for this.",
        ],
        "quick_check": {"question": "What should Sentence 2 of the 3-Sentence Formula include?", "options": ["A clear real-life example", "Unrelated quotes", "Blank space", "Only a date"], "correct_index": 0},
    },
    {
        "id": "edu_sci_ohm",
        "subject": "Physics",
        "grade_band": "Grades 8-10",
        "title": "Ohm's Law & Electric Circuits in 3 Minutes",
        "tags": "science physics electricity voltage current resistance exam catchup",
        "summary": "Ohm's Law links Voltage (V), Current (I), and Resistance (R) through V = I × R—think of water pressure pushing flow through a narrow pipe.",
        "key_points": [
            "V = Voltage (push, in Volts), I = Current (flow, in Amperes), R = Resistance (narrowing, in Ohms).",
            "To find Current: I = V / R.",
            "Example: A 12V battery across a 4-Ohm resistor gives I = 12 / 4 = 3 Amperes.",
        ],
        "quick_check": {"question": "If Voltage is 10V and Resistance is 2 Ohms, what is the Current?", "options": ["5 A", "20 A", "8 A", "0.2 A"], "correct_index": 0},
    },
    {
        "id": "edu_focus_pomo",
        "subject": "Study Habits",
        "grade_band": "All Grades",
        "title": "Catching Up After Missed School Days (15-Minute Sprint)",
        "tags": "missed school absent behind homework noisy home focus concentration routine",
        "summary": "You do not need 4 quiet hours to recover missed lessons. One focused 15-minute sprint plus a 3-minute breather rebuilds momentum safely.",
        "key_points": [
            "Step 1: Choose just ONE chapter summary or 3 practice problems.",
            "Step 2: Study for 15 minutes, then take a 3-minute stretch or water break.",
            "Step 3: Write down 1 question to ask a kind teacher or classmate tomorrow.",
        ],
        "quick_check": {"question": "What is the best first step after missing several school days?", "options": ["Pick one small 15-minute topic to start", "Try to memorize the entire textbook tonight", "Give up on school", "Skip sleeping"], "correct_index": 0},
    },
]
