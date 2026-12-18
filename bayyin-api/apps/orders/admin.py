from django.contrib import admin

from .models import Order, OrderItem, OrderStatusHistory


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    readonly_fields = ["product", "product_name", "color", "unit_price", "shipping_price", "quantity"]


class OrderStatusHistoryInline(admin.TabularInline):
    model = OrderStatusHistory
    extra = 0
    readonly_fields = ["from_status", "to_status", "changed_by", "note", "created_at"]


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ["code", "store", "customer", "status", "payment_method", "total", "created_at"]
    list_filter = ["status", "payment_method", "store"]
    search_fields = ["code", "customer__email", "shipping_phone"]
    readonly_fields = ["code", "created_at", "updated_at"]
    inlines = [OrderItemInline, OrderStatusHistoryInline]
