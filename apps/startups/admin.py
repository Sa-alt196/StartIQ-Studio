from django.contrib import admin

from .models import Industry, Service, Startup

admin.site.register(Industry)
admin.site.register(Service)


@admin.register(Startup)
class StartupAdmin(admin.ModelAdmin):
    list_display = ["name", "city", "status", "owner"]
    list_filter = ["status", "industry"]
    search_fields = ["name"]
