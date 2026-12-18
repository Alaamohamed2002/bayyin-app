"""منطق الطلبات: إنشاء الطلب، تقليل المخزون، تغيير الحالة."""
import hashlib
import json
from collections import defaultdict
from decimal import Decimal

from django.conf import settings
from django.db import transaction
from django.utils import timezone
from django.db.models import F
from rest_framework.exceptions import ValidationError

from apps.catalog.models import Product
from apps.common.validators import normalize_phone
from .models import Order, OrderItem, OrderStatusHistory


def build_fingerprint(*, items, shipping, payment_method) -> str:
    """بصمة ثابتة للطلب: نفس السلة ونفس العنوان = نفس البصمة."""
    payload = {
        "items": sorted(
            [
                {
                    "product_id": int(item["product_id"]),
                    "quantity": int(item["quantity"]),
                    "color": item.get("color", "") or "",
                }
                for item in items
            ],
            key=lambda row: (row["product_id"], row["color"]),
        ),
        "shipping_name": shipping.get("shipping_name", "").strip(),
        "shipping_phone": shipping.get("shipping_phone", "").strip(),
        "city": shipping.get("city", ""),
        "address": shipping.get("address", "").strip(),
        "payment_method": str(payment_method),
    }
    encoded = json.dumps(payload, ensure_ascii=False, sort_keys=True).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def find_recent_duplicate(*, customer, fingerprint):
    """طلب بنفس البصمة اتعمل من نفس العميل في آخر كام ثانية؟ (ضغط مزدوج)."""
    window = int(getattr(settings, "DUPLICATE_ORDER_WINDOW_SECONDS", 120))
    if window <= 0 or not fingerprint:
        return []
    since = timezone.now() - timezone.timedelta(seconds=window)
    return list(
        Order.objects.filter(
            customer=customer, request_fingerprint=fingerprint, created_at__gte=since
        ).select_related("store", "customer").prefetch_related("items", "history")
    )


def find_by_idempotency_key(*, customer, key):
    if not key:
        return []
    return list(
        Order.objects.filter(customer=customer, idempotency_key=key)
        .select_related("store", "customer")
        .prefetch_related("items", "history")
        .order_by("id")
    )


def _merge_items(items):
    """لو نفس المنتج بنفس اللون اتكرر، بنجمع الكميات."""
    merged = {}
    for item in items:
        key = (item["product_id"], item.get("color", "") or "")
        if key in merged:
            merged[key]["quantity"] += item["quantity"]
        else:
            merged[key] = {
                "product_id": item["product_id"],
                "color": item.get("color", "") or "",
                "quantity": item["quantity"],
            }
    return list(merged.values())


@transaction.atomic
def place_order(*, customer, items, shipping, payment_method, idempotency_key=""):
    """بينشئ طلب لكل متجر على حدة، ويقلّل المخزون، ويرجّع الطلبات."""
    merged = _merge_items(items)
    product_ids = {item["product_id"] for item in merged}
    products = {
        p.id: p
        for p in Product.objects.select_for_update()
        .select_related("store")
        .filter(id__in=product_ids)
    }

    max_qty = getattr(settings, "MAX_ITEM_QUANTITY", 20)
    for item in merged:
        if item["quantity"] < 1:
            raise ValidationError({"items": "الكمية لازم تكون 1 على الأقل."})
        if item["quantity"] > max_qty:
            raise ValidationError({"items": f"أقصى كمية للمنتج الواحد {max_qty}."})
        product = products.get(item["product_id"])
        if product is None:
            raise ValidationError({"items": f"مفيش منتج بالرقم {item['product_id']}."})
        if not product.is_active or not product.store.is_active:
            raise ValidationError({"items": f"«{product.name}» مش متاح للبيع دلوقتي."})
        if product.stock < item["quantity"]:
            raise ValidationError(
                {"items": f"«{product.name}» فاضل منه {product.stock} بس، وانت طالب {item['quantity']}."}
            )
        colors = {color.name for color in product.colors.all()}
        if colors and item["color"] and item["color"] not in colors:
            raise ValidationError({"items": f"اللون «{item['color']}» مش متاح لـ«{product.name}»."})
        if not colors:
            item["color"] = ""

    fingerprint = build_fingerprint(items=items, shipping=shipping, payment_method=payment_method)
    by_store = defaultdict(list)
    for item in merged:
        by_store[products[item["product_id"]].store].append(item)

    orders = []
    for store, store_items in by_store.items():
        order = Order.objects.create(
            customer=customer,
            store=store,
            payment_method=payment_method,
            shipping_name=shipping["shipping_name"].strip(),
            shipping_phone=normalize_phone(shipping["shipping_phone"]),
            city=shipping["city"],
            address=shipping["address"].strip(),
            notes=shipping.get("notes", "") or "",
            status=Order.Status.NEW,
            idempotency_key=idempotency_key or "",
            request_fingerprint=fingerprint,
        )

        subtotal = Decimal("0")
        shipping_total = Decimal("0")
        for item in store_items:
            product = products[item["product_id"]]
            OrderItem.objects.create(
                order=order,
                product=product,
                product_name=product.name,
                color=item["color"],
                unit_price=product.price,
                shipping_price=product.shipping_price,
                quantity=item["quantity"],
            )
            subtotal += product.price * item["quantity"]
            # الشحن بيتحسب مرة واحدة لكل منتج في الطلب، مش لكل قطعة
            shipping_total += product.shipping_price
            product.stock -= item["quantity"]
            product.save(update_fields=["stock"])

        order.items_subtotal = subtotal
        order.shipping_total = shipping_total
        order.total = subtotal + shipping_total
        order.save(update_fields=["items_subtotal", "shipping_total", "total"])

        OrderStatusHistory.objects.create(
            order=order,
            from_status="",
            to_status=Order.Status.NEW,
            changed_by=customer,
            note="العميل عمل الطلب",
        )
        orders.append(order)
    return orders


@transaction.atomic
def change_order_status(*, order, new_status, changed_by, note=""):
    order = Order.objects.select_for_update().get(pk=order.pk)
    if new_status not in Order.Status.values:
        raise ValidationError({"status": "حالة غير معروفة."})
    if new_status == order.status:
        raise ValidationError({"status": "الطلب في الحالة دي بالفعل."})
    if not order.can_transition_to(new_status):
        raise ValidationError(
            {"status": f"مش ممكن ننقل الطلب من «{order.get_status_display()}» لـ«{Order.Status(new_status).label}»."}
        )
    old_status = order.status
    order.status = new_status
    order.save(update_fields=["status", "updated_at"])

    if new_status == Order.Status.CANCELLED:
        # نرجّع الكميات للمخزون (بـ F عشان القيمة تكون من الداتابيز مش من الذاكرة)
        for item in order.items.all():
            Product.objects.filter(pk=item.product_id).update(stock=F("stock") + item.quantity)

    OrderStatusHistory.objects.create(
        order=order, from_status=old_status, to_status=new_status, changed_by=changed_by, note=note or ""
    )
    return order
