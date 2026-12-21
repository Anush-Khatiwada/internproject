def localized(value, lang="en"):
    """Resolve {"en": ..., "ne": ...} to one language, falling back to English."""
    if isinstance(value, dict):
        return value.get(lang) or value.get("en") or ""
    return value or ""