from decimal import Decimal

from django.conf import settings
from rest_framework import serializers

from apps.catalog.models import Product
from apps.common.choices import GOVERNORATES
from apps.common.validators import validate_phone
from apps.stores.serializers import StorePublicSerializer
from .models import Order, OrderItem, OrderStatusHistory


class OrderItemInputSerializer(serializers.Serializer):
    product_id = serializers.IntegerField(min_value=1)
    quantity = serializers.IntegerField(min_value=1, max_value=50, default=1)
    color = serializers.CharField(max_length=40, required=False, allow_blank=True, default="")


class OrderCreateSerializer(serializers.Serializer):
    items = OrderItemInputSerializer(many=True, allow_empty=False)
    shipping_name = serializers.CharField(max_length=120)
    shipping_phone = serializers.CharField(max_length=20)
    city = serializers.ChoiceField(choices=GOVERNORATES)
    address = serializers.CharField(max_length=500)
    notes = serializers.CharField(max_length=300, required=False, allow_blank=True, default="")
    payment_method = serializers.ChoiceField(
        choices=Order.PaymentMethod.choices, default=Order.PaymentMethod.COD
    )
    # ممكن تتبعت في الهيدر Idempotency-Key أو هنا
    idempotency_key = serializers.CharField(max_length=64, required=False, allow_blank=True, write_only=True)

    def validate_shipping_name(self, value):
        if len(value.strip()) < 3:
            raise serializers.ValidationError("اكتبي اسم المستلم بالكامل.")
        return value.strip()

    def validate_shipping_phone(self, value):
        return validate_phone(value)

    def validate_address(self, value):
        if len(value.strip()) < 10:
            raise serializers.ValidationError("اكتبي العنوان بالتفصيل (الشارع وعلامة قريبة).")
        return value.strip()

    def validate_payment_method(self, value):
        if value == Order.PaymentMethod.ONLINE and not getattr(settings, "ONLINE_PAYMENTS_ENABLED", False):
            raise serializers.ValidationError(
                "الدفع الأونلاين لسه مش شغال. اختاري الدفع عند الاستلام دلوقتي."
            )
        return value

    def validate_items(self, value):
        if len(value) > 30:
            raise serializers.ValidationError("الطلب فيه منتجات كتير أوي.")
        ids = [item["product_id"] for item in value]
        found = set(Product.objects.filter(id__in=ids).values_list("id", flat=True))
        missing = [str(i) for i in ids if i not in found]
        if missing:
            raise serializers.ValidationError(f"مفيش منتج بالأرقام دي: {', '.join(missing)}")
        return value


class OrderItemSerializer(serializers.ModelSerializer):
    line_total = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)
    product_slug = serializers.CharField(source="product.slug", read_only=True)

    class Meta:
        model = OrderItem
        fields = ["id", "product", "product_slug", "product_name", "color", "unit_price", "shipping_price", "quantity", "line_total"]


class OrderStatusHistorySerializer(serializers.ModelSerializer):
    from_label = serializers.SerializerMethodField()
    to_label = serializers.CharField(source="get_to_status_display", read_only=True)

    class Meta:
        model = OrderStatusHistory
        fields = ["id", "from_status", "from_label", "to_status", "to_label", "note", "created_at"]

    def get_from_label(self, obj):
        return Order.Status(obj.from_status).label if obj.from_status else ""


class CustomerMiniSerializer(serializers.Serializer):
    id = serializers.IntegerField(read_only=True)
    full_name = serializers.CharField(read_only=True)
    phone = serializers.CharField(read_only=True)


class OrderSerializer(serializers.ModelSerializer):
    items = OrderItemSerializer(many=True, read_only=True)
    history = OrderStatusHistorySerializer(many=True, read_only=True)
    store = StorePublicSerializer(read_only=True)
    status_label = serializers.CharField(source="get_status_display", read_only=True)
    payment_method_label = serializers.CharField(source="get_payment_method_display", read_only=True)
    payment_status_label = serializers.CharField(source="get_payment_status_display", read_only=True)
    city_label = serializers.CharField(read_only=True)
    items_count = serializers.IntegerField(read_only=True)
    customer = CustomerMiniSerializer(read_only=True)
    next_statuses = serializers.SerializerMethodField()

    class Meta:
        model = Order
        fields = [
            "code", "status", "status_label", "next_statuses", "payment_method", "payment_method_label",
            "payment_status", "payment_status_label", "store", "customer",
            "shipping_name", "shipping_phone", "city", "city_label", "address", "notes",
            "items_subtotal", "shipping_total", "total", "items_count", "items", "history",
            "created_at", "updated_at",
        ]

    def get_next_statuses(self, obj):
        return [
            {"value": status, "label": Order.Status(status).label}
            for status in Order.ALLOWED_TRANSITIONS.get(obj.status, set())
        ]


class OrderStatusUpdateSerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices=Order.Status.choices)
    note = serializers.CharField(max_length=200, required=False, allow_blank=True, default="")
