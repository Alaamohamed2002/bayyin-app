from django.contrib import admin

from .models import Store


@admin.register(Store)
class StoreAdmin(admin.ModelAdmin):
    list_display = ["name", "owner", "seller_type", "city", "is_active", "created_at"]
    list_filter = ["seller_type", "city", "is_active"]
    search_fields = ["name", "owner__email", "owner__full_name"]
    prepopulated_fields = {}
    readonly_fields = ["slug", "created_at", "updated_at", "rating_average", "rating_count"]
