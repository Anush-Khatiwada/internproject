ONBOARDING_QUESTIONS = [
    {
        "id": "primary_need",
        "type": "single_choice",
        "question": {"en": "What do you need help with right now?", "ne": "तपाईंलाई अहिले कस्तो सहयोग चाहिन्छ?"},
        "options": [
            {"value": "relationship", "label": {"en": "Relationship support", "ne": "सम्बन्ध सम्बन्धी सहयोग"}},
            {"value": "just_talk", "label": {"en": "I just want to talk to someone", "ne": "म कसैसँग कुरा गर्न चाहन्छु"}},
            {"value": "stress", "label": {"en": "Stress or anxiety", "ne": "तनाव वा चिन्ता"}},
            {"value": "low_mood", "label": {"en": "Feeling low or sad", "ne": "मन खिन्न वा दुखी छ"}},
            {"value": "crisis", "label": {"en": "I need urgent help", "ne": "मलाई तत्काल सहयोग चाहिन्छ"}},
            {"value": "not_sure", "label": {"en": "I am not sure yet", "ne": "मलाई थाहा छैन"}},
        ],
    },
    {
        "id": "relationship_status",
        "type": "single_choice",
        "question": {"en": "What is your relationship status?", "ne": "तपाईंको सम्बन्धको स्थिति के हो?"},
        "options": [
            {"value": "single", "label": {"en": "Single", "ne": "अविवाहित"}},
            {"value": "in_relationship", "label": {"en": "In a relationship", "ne": "प्रेम सम्बन्धमा"}},
            {"value": "married", "label": {"en": "Married", "ne": "विवाहित"}},
            {"value": "separated", "label": {"en": "Separated", "ne": "छुट्टिएको"}},
            {"value": "divorced", "label": {"en": "Divorced", "ne": "सम्बन्ध विच्छेद"}},
            {"value": "complicated", "label": {"en": "It's complicated", "ne": "जटिल छ"}},
        ],
    },
    {
        "id": "preferred_professional_gender",
        "type": "single_choice",
        "question": {"en": "Who would you feel more comfortable talking to?", "ne": "कसैसँग कुरा गर्दा तपाईंलाई सजिलो हुन्छ?"},
        "options": [
            {"value": "any", "label": {"en": "No preference", "ne": "कुनै फरक पर्दैन"}},
            {"value": "female", "label": {"en": "A woman", "ne": "महिला"}},
            {"value": "male", "label": {"en": "A man", "ne": "पुरुष"}},
        ],
    },
    {
        "id": "budget",
        "type": "single_choice",
        "question": {"en": "What can you afford for a session?", "ne": "एक सत्रको लागि तपाईं कति खर्च गर्न सक्नुहुन्छ?"},
        "options": [
            {"value": "free", "label": {"en": "Only free options", "ne": "निःशुल्क मात्र"}},
            {"value": "low_cost", "label": {"en": "Low-cost options", "ne": "कम खर्च"}},
            {"value": "any", "label": {"en": "Whatever is needed", "ne": "जुनसुकै"}},
        ],
    },
]