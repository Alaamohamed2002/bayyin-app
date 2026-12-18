from decimal import Decimal

from django.db import IntegrityError
from django.db.models import Count, Q, Sum
from django.utils import timezone
from rest_framework import generics, status
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.common.permissions import IsOrderParticipant, IsSellerWithStore, seller_store
from .models import Order
from .serializers import (
    OrderCreateSerializer,
    OrderSerializer,
    OrderStatusUpdateSerializer,
)
from .services import (
    build_fingerprint,
    change_order_status,
    find_by_idempotency_key,
    find_recent_duplicate,
    place_order,
)


def orders_for(user):
    return Order.objects.select_related("store", "customer").prefetch_related("items", "history")


class MyOrderListView(generics.ListAPIView):
    """طلبات العميل نفسه (زي شاشة «طلباتي وتتبعها»)."""

    permission_classes = [IsAuthenticated]
    serializer_class = OrderSerializer

    def get_queryset(self):
        return orders_for(self.request.user).filter(customer=self.request.user)


class PlaceOrderView(APIView):
    """إتمام الطلب: لو السلة فيها منتجات من أكتر من متجر، بيتعمل طلب لكل متجر."""

    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = OrderCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        key = (request.headers.get("Idempotency-Key") or data.get("idempotency_key") or "").strip()[:64]

        shipping = {
            "shipping_name": data["shipping_name"],
            "shipping_phone": data["shipping_phone"],
            "city": data["city"],
            "address": data["address"],
            "notes": data.get("notes", ""),
        }

        def reused(orders):
            return Response(
                {"orders": OrderSerializer(orders, many=True).data, "reused": True},
                status=status.HTTP_200_OK,
            )

        # 1) نفس المفتاح: الطلب اتعمل قبل كده، بنرجّعه زي ما هو
        if key:
            existing = find_by_idempotency_key(customer=request.user, key=key)
            if existing:
                return reused(existing)

        # 2) نفس السلة ونفس العنوان في وقت قصير: غالبًا ضغط مرتين
        fingerprint = build_fingerprint(
            items=data["items"], shipping=shipping, payment_method=data["payment_method"]
        )
        duplicates = find_recent_duplicate(customer=request.user, fingerprint=fingerprint)
        if duplicates:
            return reused(duplicates)

        try:
            orders = place_order(
                customer=request.user,
                items=data["items"],
                shipping=shipping,
                payment_method=data["payment_method"],
                idempotency_key=key,
            )
        except IntegrityError:
            # اتنين طلبوا في نفس اللحظة بنفس المفتاح
            existing = find_by_idempotency_key(customer=request.user, key=key)
            if existing:
                return reused(existing)
            raise

        payload = OrderSerializer(orders, many=True).data
        return Response({"orders": payload, "reused": False}, status=status.HTTP_201_CREATED)


class OrderDetailView(generics.RetrieveAPIView):
    permission_classes = [IsAuthenticated, IsOrderParticipant]
    serializer_class = OrderSerializer
    lookup_field = "code"

    def get_queryset(self):
        """الطلب بيظهر بس لصاحبه أو لصاحب المتجر، وغيره بياخد 404 مش 403."""
        user = self.request.user
        store = seller_store(user)
        queryset = orders_for(user)
        if store is not None:
            return queryset.filter(Q(customer=user) | Q(store=store))
        return queryset.filter(customer=user)


class CancelOrderView(APIView):
    """العميل يقدر يلغي طلبه قبل ما يتشحن."""

    permission_classes = [IsAuthenticated]

    def post(self, request, code):
        order = Order.objects.filter(code=code, customer=request.user).first()
        if order is None:
            return Response({"detail": "مفيش طلب بالرقم ده."}, status=status.HTTP_404_NOT_FOUND)
        order = change_order_status(
            order=order, new_status=Order.Status.CANCELLED, changed_by=request.user, note="العميل لغى الطلب"
        )
        return Response(OrderSerializer(order).data)


class SellerOrderListView(generics.ListAPIView):
    permission_classes = [IsAuthenticated, IsSellerWithStore]
    serializer_class = OrderSerializer

    def get_queryset(self):
        store = seller_store(self.request.user)
        qs = orders_for(self.request.user).filter(store=store)
        status_filter = self.request.query_params.get("status")
        if status_filter in Order.Status.values:
            qs = qs.filter(status=status_filter)
        return qs


class SellerOrderStatusView(APIView):
    permission_classes = [IsAuthenticated, IsSellerWithStore]

    def post(self, request, code):
        store = seller_store(request.user)
        order = Order.objects.filter(code=code, store=store).first()
        if order is None:
            raise PermissionDenied("الطلب ده مش لمتجرك.")
        serializer = OrderStatusUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        order = change_order_status(
            order=order,
            new_status=serializer.validated_data["status"],
            changed_by=request.user,
            note=serializer.validated_data.get("note", ""),
        )
        return Response(OrderSerializer(order).data)


class SellerSummaryView(APIView):
    """أرقام لوحة البائع: كلها محسوبة من الطلبات الحقيقية في استعلام واحد."""

    permission_classes = [IsAuthenticated, IsSellerWithStore]

    def get(self, request):
        store = seller_store(request.user)
        now = timezone.localtime()
        month_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)

        orders = Order.objects.filter(store=store)
        totals = orders.aggregate(
            # مش بنسميها total عشان متتلخبطش مع حقل total في Sum
            count=Count("id"),
            new=Count("id", filter=Q(status=Order.Status.NEW)),
            confirmed=Count("id", filter=Q(status=Order.Status.CONFIRMED)),
            preparing=Count("id", filter=Q(status=Order.Status.PREPARING)),
            shipped=Count("id", filter=Q(status=Order.Status.SHIPPED)),
            delivered=Count("id", filter=Q(status=Order.Status.DELIVERED)),
            cancelled=Count("id", filter=Q(status=Order.Status.CANCELLED)),
            month_total=Count("id", filter=Q(created_at__gte=month_start) & ~Q(status=Order.Status.CANCELLED)),
            sales_total=Sum("total", filter=Q(status=Order.Status.DELIVERED)),
            month_sales_total=Sum(
                "total", filter=Q(status=Order.Status.DELIVERED, created_at__gte=month_start)
            ),
            pending_total=Sum("total", filter=~Q(status__in=[Order.Status.DELIVERED, Order.Status.CANCELLED])),
        )

        active_orders = orders.exclude(status=Order.Status.CANCELLED)
        products = store.products.filter(is_active=True)
        low_stock = products.filter(stock__gt=0, stock__lte=3).order_by("stock")[:10]

        recent = (
            active_orders.select_related("customer")
            .prefetch_related("items")
            .order_by("-created_at")[:5]
        )

        def money(value):
            return f"{value:.2f}" if value is not None else "0.00"

        return Response(
            {
                "store": {"id": store.id, "name": store.name, "slug": store.slug},
                "money": {
                    "sales_total": money(totals["sales_total"]),
                    "month_sales_total": money(totals["month_sales_total"]),
                    "pending_total": money(totals["pending_total"]),
                    "note": "المبيعات = الطلبات اللي اتسلّمت فعلاً",
                },
                "orders": {
                    "total": totals["count"],
                    "new": totals["new"],
                    "in_progress": totals["confirmed"] + totals["preparing"] + totals["shipped"],
                    "delivered": totals["delivered"],
                    "cancelled": totals["cancelled"],
                    "month_total": totals["month_total"],
                    "by_status": [
                        {"value": value, "label": Order.Status(value).label, "count": totals[key]}
                        for key, value in [
                            ("new", Order.Status.NEW),
                            ("confirmed", Order.Status.CONFIRMED),
                            ("preparing", Order.Status.PREPARING),
                            ("shipped", Order.Status.SHIPPED),
                            ("delivered", Order.Status.DELIVERED),
                            ("cancelled", Order.Status.CANCELLED),
                        ]
                    ],
                },
                "products": {
                    "total": products.count(),
                    "out_of_stock": products.filter(stock=0).count(),
                    "low_stock": [
                        {
                            "id": product.id,
                            "name": product.name,
                            "stock": product.stock,
                            "thumb_url": self._thumb(product, request),
                        }
                        for product in low_stock
                    ],
                },
                "recent_orders": [
                    {
                        "code": order.code,
                        "customer_name": order.customer.full_name,
                        "items_count": order.items_count,
                        "total": money(order.total),
                        "status": order.status,
                        "status_label": order.get_status_display(),
                        "created_at": order.created_at,
                    }
                    for order in recent
                ],
            }
        )

    @staticmethod
    def _thumb(product, request):
        image = product.images.first()
        if image is None:
            return None
        field = image.thumb or image.image
        return request.build_absolute_uri(field.url)
