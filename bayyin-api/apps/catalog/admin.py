from django.contrib import admin

from .models import Category, Product, ProductColor, ProductImage


class ProductImageInline(admin.TabularInline):
    model = ProductImage
    extra = 1


class ProductColorInline(admin.TabularInline):
    model = ProductColor
    extra = 1


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ["name", "slug", "position"]
    search_fields = ["name"]


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ["name", "store", "category", "price", "shipping_price", "final_price", "stock", "is_active"]
    list_filter = ["category", "is_active", "store"]
    search_fields = ["name", "store__name"]
    inlines = [ProductImageInline, ProductColorInline]
    readonly_fields = ["created_at", "updated_at"]

    @admin.display(description="السعر النهائي")
    def final_price(self, obj):
        return obj.final_price
