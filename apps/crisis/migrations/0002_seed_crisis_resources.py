"""Seed the crisis_resources table with published Nepal helplines.

A freshly migrated database would otherwise serve an empty crisis list — the
page the user is most likely to open in an emergency. These rows use the
numbers most consistently published by the organisations themselves and by
Nepali news outlets (OnlineKhabar, Nepali Times, TPO Nepal).

IMPORTANT: phone-verify every number before launch and re-check them on a
regular schedule (numbers change; a dead crisis line is worse than none).
"""

from django.db import migrations

SEED_RESOURCES = [
    {
        "name": "National Suicide Prevention Helpline (Mental Hospital / TPO Nepal)",
        "phone": "1166",
        "alt_phone": "",
        "description": {
            "en": "Government suicide-prevention helpline run with TPO Nepal. Free, confidential, 24/7.",
            "ne": "टीपीओ नेपालसँग साझेदारीमा सञ्चालित सरकारी आत्महत्या रोकथाम हेल्पलाइन। निःशुल्क, गोपनीय, २४/७।",
        },
        "region": "Nationwide",
        "is_24_7": True,
        "priority": 1,
    },
    {
        "name": "TUTH Suicide Prevention Hotline",
        "phone": "9840021600",
        "alt_phone": "",
        "description": {
            "en": "Free suicide-prevention helpline run by Tribhuvan University Teaching Hospital. Trained responders, day and night.",
            "ne": "त्रिभुवन विश्वविद्यालय शिक्षण अस्पतालद्वारा सञ्चालित निःशुल्क आत्महत्या रोकथाम हेल्पलाइन।",
        },
        "region": "Nationwide",
        "is_24_7": True,
        "priority": 2,
    },
    {
        "name": "Patan Hospital Suicide Prevention Helpline",
        "phone": "9813476123",
        "alt_phone": "",
        "description": {
            "en": "24-hour suicide prevention helpline operated by Patan Hospital since 2016.",
            "ne": "सन् २०१६ देखि पाटन अस्पतालद्वारा सञ्चालित २४-घण्टा आत्महत्या रोकथाम हेल्पलाइन।",
        },
        "region": "Nationwide",
        "is_24_7": True,
        "priority": 3,
    },
    {
        "name": "TPO Nepal Psychosocial Counselling Helpline",
        "phone": "16600102005",
        "alt_phone": "",
        "description": {
            "en": "Transcultural Psychosocial Organization Nepal's free counselling helpline (Mon–Fri, office hours).",
            "ne": "ट्रान्सकल्चरल साइकोसोसियल अर्गनाइजेसन नेपालको निःशुल्क परामर्श हेल्पलाइन (सोम–शुक्र, कार्यालय समय)।",
        },
        "region": "Nationwide",
        "is_24_7": False,
        "priority": 4,
    },
    {
        "name": "Nepal Police Emergency",
        "phone": "100",
        "alt_phone": "",
        "description": {
            "en": "If someone is in immediate physical danger, call the police emergency line first.",
            "ne": "यदि कसैको तत्काल शारीरिक खतरा छ भने पहिले प्रहरी आपतकालीन नम्बरमा फोन गर्नुहोस्।",
        },
        "region": "Nationwide",
        "is_24_7": True,
        "priority": 5,
    },
    {
        "name": "Ambulance / Emergency Medical",
        "phone": "102",
        "alt_phone": "",
        "description": {
            "en": "National ambulance dispatch for medical emergencies.",
            "ne": "चिकित्सा आपतकालीन अवस्थाका लागि राष्ट्रिय एम्बुलेन्स सेवा।",
        },
        "region": "Nationwide",
        "is_24_7": True,
        "priority": 6,
    },
]


def seed(apps, schema_editor):
    CrisisResource = apps.get_model("crisis", "CrisisResource")
    for row in SEED_RESOURCES:
        # Idempotent: never duplicates or overwrites rows that already exist
        # (e.g. entries an operator added or edited through the admin).
        CrisisResource.objects.get_or_create(
            name=row["name"],
            defaults={
                "phone": row["phone"],
                "alt_phone": row["alt_phone"],
                "description": row["description"],
                "region": row["region"],
                "is_24_7": row["is_24_7"],
                "priority": row["priority"],
                "is_active": True,
            },
        )


def unseed(apps, schema_editor):
    CrisisResource = apps.get_model("crisis", "CrisisResource")
    names = [row["name"] for row in SEED_RESOURCES]
    CrisisResource.objects.filter(name__in=names).delete()


class Migration(migrations.Migration):

    dependencies = [
        ("crisis", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(seed, unseed),
    ]
