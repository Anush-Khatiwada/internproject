from .localization import localized


class LocalizedSerializerMixin:
    """Resolves LocalizedField values using ?lang=ne param or user.preferred_language."""
    localized_fields = ()

    def _lang(self):
        request = self.context.get("request")
        lang = request.query_params.get("lang") if request else None
        user = getattr(request, "user", None)
        if not lang and user and user.is_authenticated:
            lang = user.preferred_language
        return lang or "en"

    def to_representation(self, instance):
        data = super().to_representation(instance)
        lang = self._lang()
        for field in self.localized_fields:
            if field in data:
                data[field] = localized(data[field], lang)
        return data