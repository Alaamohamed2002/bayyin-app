from django.db.models import Count, F, Max, Min, Prefetch, Q
from django.shortcuts import get_object_or_404
from rest_framework import generics, status
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.common.permissions import IsSeller
from .models import Store
from apps.catalog.models import Product
from apps.catalog.serializers import ProductPublicSerializer
from apps.common.validators import validate_product_image
from .serializers import StorePublicSerializer, StoreWriteSerializer


STORE_SORT = {"featured": "-created_at", "newest": "-created_at", "price_low": "final_price_value", "price_high": "-final_price_value"}


def public_stores():
    """المتاجر الظاهرة، مع أرقام محسوبة في الاستعلام نفسه بدل استعلام لكل متجر."""
    return (
        Store.objects.filter(is_active=True, owner__is_active=True)
        .select_related("owner")
        .annotate(
            products_count_active=Count("products", filter=Q(products__is_active=True), distinct=True),
            min_final_price=Min(F("products__price") + F("products__shipping_price"), filter=Q(products__is_active=True)),
            max_final_price=Max(F("products__price") + F("products__shipping_price"), filter=Q(products__is_active=True)),
        )
        .prefetch_related(
            Prefetch(
                "products",
                queryset=Product.objects.filter(is_active=True).select_related("category"),
                to_attr="active_products",
            )
        )
        .order_by("name")
    )


class StoreListView(generics.ListAPIView):
    """كل المتاجر الظاهرة، للجميع."""

    permission_classes = [AllowAny]
    serializer_class = StorePublicSerializer
    queryset = public_stores()


class StoreDetailView(generics.RetrieveAPIView):
    permission_classes = [AllowAny]
    serializer_class = StorePublicSerializer
    lookup_field = "slug"
    queryset = public_stores()


class StoreProductListView(generics.ListAPIView):
    """منتجات متجر واحد — اللي شاشة المتجر بتعرضها."""

    permission_classes = [AllowAny]
    serializer_class = ProductPublicSerializer

    def get_queryset(self):
        store = get_object_or_404(Store, slug=self.kwargs["slug"], is_active=True, owner__is_active=True)
        queryset = (
            Product.objects.filter(store=store, is_active=True)
            .select_related("store", "category")
            .prefetch_related("images", "colors")
            .annotate(final_price_value=F("price") + F("shipping_price"))
        )
        sort = self.request.query_params.get("sort", "newest")
        return queryset.order_by(STORE_SORT.get(sort, "-created_at"))


class MyStoreView(APIView):
    """متجر البائع: إنشاء أول مرة، وقراءة وتعديل بعد كده."""

    permission_classes = [IsAuthenticated, IsSeller]

    def get(self, request):
        store = getattr(request.user, "store", None)
        if store is None:
            return Response({"detail": "لسه معندكش متجر."}, status=status.HTTP_404_NOT_FOUND)
        return Response(StorePublicSerializer(store).data)

    def post(self, request):
        if getattr(request.user, "store", None) is not None:
            raise ValidationError({"detail": "عندك متجر بالفعل. عدّليه بدل ما تعملي واحد تاني."})
        serializer = StoreWriteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        store = serializer.save(owner=request.user)
        return Response(StorePublicSerializer(store).data, status=status.HTTP_201_CREATED)

    def patch(self, request):
        store = getattr(request.user, "store", None)
        if store is None:
            return Response({"detail": "لسه معندكش متجر."}, status=status.HTTP_404_NOT_FOUND)
        serializer = StoreWriteSerializer(store, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(StorePublicSerializer(store).data)


class StoreLogoView(APIView):
    """رفع أو مسح لوجو المتجر (ملف واحد)."""

    permission_classes = [IsAuthenticated, IsSeller]
    parser_classes = [MultiPartParser, FormParser]

    def post(self, request):
        store = getattr(request.user, "store", None)
        if store is None:
            return Response({"detail": "اعملي متجر الأول."}, status=status.HTTP_404_NOT_FOUND)
        upload = request.FILES.get("logo")
        if upload is None:
            raise ValidationError({"logo": "ارفعي صورة في الحقل logo."})
        validate_product_image(upload)
        store.logo = upload
        store.save(update_fields=["logo", "updated_at"])
        return Response(StorePublicSerializer(store, context={"request": request}).data, status=status.HTTP_200_OK)

    def delete(self, request):
        store = getattr(request.user, "store", None)
        if store is None:
            return Response({"detail": "اعملي متجر الأول."}, status=status.HTTP_404_NOT_FOUND)
        store.logo.delete(save=False)
        store.logo = None
        store.save(update_fields=["logo", "updated_at"])
        return Response(StorePublicSerializer(store, context={"request": request}).data)
