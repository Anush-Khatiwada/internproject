from datetime import datetime

from django.contrib import admin

from .models import Professional


class ProfessionalAdmin(admin.ModelAdmin):
    Professional.verification_status = "verified"
    Professional.verified_at = datetime.now()


admin.site.register(Professional, ProfessionalAdmin)


