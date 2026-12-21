from django.db import models


class LocalizedField(models.JSONField):
    """Bilingual text stored as {"en": "...", "ne": "..."}. Resolve with localized()."""