"""الطلبات: كل طلب لمتجر واحد، وفيه بنود وأسعار متسجلة وقت الشراء، وتاريخ حالات."""
from decimal import Decimal

from django.conf import settings
from django.db import models

from apps.catalog.models import Product
from apps.common.choices import GOVERNORATES
from apps.stores.models import Store


class Order(models.Model):
    class Status(models.TextChoices):
        NEW = "new", "تم استلام الطلب"
        CONFIRMED = "confirmed", "التاجر أكد الطلب"
        PREPARING = "preparing", "اتجهز للشحن"
        SHIPPED = "shipped", "في الطريق إليك"
        DELIVERED = "delivered", "اتسلم"
        CANCELLED = "cancelled", "اتلغى"

    class PaymentMethod(models.TextChoices):
        COD = "cod", "الدفع عند الاستلام"
        ONLINE = "online", "دفع أونلاين"

    class PaymentStatus(models.TextChoices):
        UNPAID = "unpaid", "مش مدفوع"
        PAID = "paid", "مدفوع"
        REFUNDED = "refunded", "اترجّع"

    # الحالات المسموح الانتقال بينها
    ALLOWED_TRANSITIONS = {
        Status.NEW: {Status.CONFIRMED, Status.CANCELLED},
        Status.CONFIRMED: {Status.PREPARING, Status.CANCELLED},
        Status.PREPARING: {Status.SHIPPED, Status.CANCELLED},
        Status.SHIPPED: {Status.DELIVERED, Status.CANCELLED},
        Status.DELIVERED: set(),
        Status.CANCELLED: set(),
    }

    code = models.CharField("رقم الطلب", max_length=20, unique=True, blank=True)
    # حماية من الضغط مرتين: مفتاح من العميل + بصمة للطلب نفسه
    idempotency_key = models.CharField("مفتاح الطلب", max_length=64, blank=True, db_index=True)
    request_fingerprint = models.CharField("بصمة الطلب", max_length=64, blank=True, db_index=True)
    customer = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="orders", verbose_name="العميل"
    )
    store = models.ForeignKey(Store, on_delete=models.PROTECT, related_name="orders", verbose_name="المتجر")

    status = models.CharField("الحالة", max_length=12, choices=Status.choices, default=Status.NEW)
    payment_method = models.CharField(
        "طريقة الدفع", max_length=10, choices=PaymentMethod.choices, default=PaymentMethod.COD
    )
    payment_status = models.CharField(
        "حالة الدفع", max_length=10, choices=PaymentStatus.choices, default=PaymentStatus.UNPAID
    )

    shipping_name = models.CharField("اسم المستلم", max_length=120)
    shipping_phone = models.CharField("موبايل المستلم", max_length=20)
    city = models.CharField("المحافظة", max_length=30, choices=GOVERNORATES)
    address = models.TextField("العنوان")
    notes = models.CharField("ملاحظات", max_length=300, blank=True)

    items_subtotal = models.DecimalField("إجمالي المنتجات", max_digits=10, decimal_places=2, default=Decimal("0"))
    shipping_total = models.DecimalField("إجمالي الشحن", max_digits=10, decimal_places=2, default=Decimal("0"))
    total = models.DecimalField("الإجمالي النهائي", max_digits=10, decimal_places=2, default=Decimal("0"))

    created_at = models.DateTimeField("اتعمل", auto_now_add=True)
    updated_at = models.DateTimeField("اتعدّل", auto_now=True)

    class Meta:
        verbose_name = "طلب"
        verbose_name_plural = "الطلبات"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["store", "status"]),
            models.Index(fields=["customer", "-created_at"]),
        ]
        constraints = [
            # نفس المفتاح لنفس العميل لنفس المتجر ميتكررش، حتى لو الطلبات جت في نفس اللحظة
            models.UniqueConstraint(
                fields=["customer", "idempotency_key", "store"],
                condition=~models.Q(idempotency_key=""),
                name="unique_idempotency_key_per_store",
            ),
        ]

    def __str__(self):
        return f"{self.code} — {self.store.name}"

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        if not self.code:
            # رقم ظاهر للعميل، مبني على المعرّف الداخلي فمش بيتكرر
            Order.objects.filter(pk=self.pk).update(code=f"BY-{100000 + self.pk}")
            self.code = f"BY-{100000 + self.pk}"

    @property
    def items_count(self) -> int:
        return sum(item.quantity for item in self.items.all())

    @property
    def city_label(self) -> str:
        return dict(GOVERNORATES).get(self.city, self.city)

    @property
    def is_final(self) -> bool:
        return self.status in {self.Status.DELIVERED, self.Status.CANCELLED}

    def can_transition_to(self, new_status: str) -> bool:
        return new_status in self.ALLOWED_TRANSITIONS.get(self.status, set())


class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="items", verbose_name="الطلب")
    product = models.ForeignKey(Product, on_delete=models.PROTECT, related_name="order_items", verbose_name="المنتج")
    # نسخة من بيانات المنتج وقت الشراء: لو البائع غيّر الاسم أو السعر، الطلب القديم مبيتأثرش
    product_name = models.CharField("اسم المنتج وقت الشراء", max_length=160)
    color = models.CharField("اللون", max_length=40, blank=True)
    unit_price = models.DecimalField("سعر الوحدة", max_digits=10, decimal_places=2)
    shipping_price = models.DecimalField("شحن البند", max_digits=10, decimal_places=2, default=Decimal("0"))
    quantity = models.PositiveSmallIntegerField("الكمية", default=1)

    class Meta:
        verbose_name = "بند طلب"
        verbose_name_plural = "بنود الطلب"
        ordering = ["id"]

    def __str__(self):
        return f"{self.quantity} × {self.product_name}"

    @property
    def line_total(self) -> Decimal:
        """سعر البند = (سعر الوحدة × الكمية) + شحن البند مرة واحدة."""
        return (self.unit_price * self.quantity) + self.shipping_price


class OrderStatusHistory(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="history", verbose_name="الطلب")
    from_status = models.CharField("من", max_length=12, choices=Order.Status.choices, blank=True)
    to_status = models.CharField("إلى", max_length=12, choices=Order.Status.choices)
    changed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, verbose_name="غيّرها"
    )
    note = models.CharField("ملاحظة", max_length=200, blank=True)
    created_at = models.DateTimeField("الوقت", auto_now_add=True)

    class Meta:
        verbose_name = "تغيير حالة"
        verbose_name_plural = "تاريخ الحالات"
        ordering = ["created_at", "id"]

    def __str__(self):
        return f"{self.order.code}: {self.from_status or '—'} → {self.to_status}"
