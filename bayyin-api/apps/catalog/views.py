from django.db.models import F, Q
from rest_framework import generics, status
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.common.arabic import arabic_skeleton, normalize_query
from apps.common.permissions import IsProductOwner, IsSellerWithStore, seller_store
from .models import Category, Product, ProductImage
from .serializers import (
    CategorySerializer,
    ProductImageSerializer,
    ProductPublicSerializer,
    ProductWriteSerializer,
    SellerProductSerializer,
)

SORT_MAP = {
    "featured": "-created_at",
    "newest": "-created_at",
    "price_low": "final_price_value",
    "price_high": "-final_price_value",
}


class CategoryListView(generics.ListAPIView):
    permission_classes = [AllowAny]
    serializer_class = CategorySerializer
    pagination_class = None
    queryset = Category.objects.all()


class ProductListView(generics.ListAPIView):
    """السوق: بحث + فلترة بالتصنيف أو المتجر + ترتيب بالسعر النهائي."""

    permission_classes = [AllowAny]
    serializer_class = ProductPublicSerializer

    def get_queryset(self):
        qs = (
            Product.objects.filter(is_active=True, store__is_active=True, store__owner__is_active=True)
            .select_related("store", "category")
            .prefetch_related("images", "colors")
            .annotate(final_price_value=F("price") + F("shipping_price"))
        )
        params = self.request.query_params
        category = params.get("category")
        if category:
            qs = qs.filter(category__slug=category)
        store_slug = params.get("store")
        if store_slug:
            qs = qs.filter(store__slug=store_slug)
        search = params.get("search")
        if search and search.strip():
            term = normalize_query(search)
            exact = qs.filter(search_text__icontains=term)
            if exact.exists():
                qs = exact
            else:
                # احتياطي: مطابقة الهيكل بدون حروف العلة (مصابيح ↔ مصباح)
                skeleton = arabic_skeleton(normalize_query(search))
                qs = qs.filter(search_skeleton__icontains=skeleton) if skeleton else exact
        in_stock = params.get("in_stock")
        if in_stock in {"1", "true", "yes"}:
            qs = qs.filter(stock__gt=0)
        sort = params.get("sort", "featured")
        return qs.order_by(SORT_MAP.get(sort, "-created_at"))


class ProductDetailView(generics.RetrieveAPIView):
    permission_classes = [AllowAny]
    serializer_class = ProductPublicSerializer
    queryset = (
        Product.objects.filter(is_active=True, store__is_active=True)
        .select_related("store", "category")
        .prefetch_related("images", "colors")
    )


class MyProductListView(generics.ListCreateAPIView):
    """منتجات البائع نفسه."""

    permission_classes = [IsAuthenticated, IsSellerWithStore]
    serializer_class = SellerProductSerializer

    def get_queryset(self):
        store = seller_store(self.request.user)
        return Product.objects.filter(store=store).select_related("category").prefetch_related("colors", "images")

    def perform_create(self, serializer):
        store = seller_store(self.request.user)
        serializer.save(store=store)


class MyProductDetailView(generics.RetrieveUpdateDestroyAPIView):
    permission_classes = [IsAuthenticated, IsSellerWithStore, IsProductOwner]
    serializer_class = SellerProductSerializer
    lookup_field = "pk"

    def get_queryset(self):
        store = seller_store(self.request.user)
        return Product.objects.filter(store=store).select_related("category").prefetch_related("colors", "images")

    def perform_destroy(self, instance):
        # الحذف ناعم: الطلبات القديمة بتفضل شايفة اسم المنتج وسعره وقت الشراء
        instance.is_active = False
        instance.save(update_fields=["is_active"])


class ProductImageUploadView(APIView):
    permission_classes = [IsAuthenticated, IsSellerWithStore]
    parser_classes = [JSONParser, MultiPartParser, FormParser]

    def get_product(self, request, pk):
        store = seller_store(request.user)
        product = Product.objects.filter(pk=pk, store=store).first()
        if product is None:
            raise PermissionDenied("المنتج ده مش بتاعك.")
        return product

    def post(self, request, pk):
        product = self.get_product(request, pk)
        if product.images.count() >= 6:
            raise ValidationError("الحد الأقصى 6 صور للمنتج. امسحي صورة الأول.")
        serializer = ProductImageSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        is_primary = serializer.validated_data.get("is_primary", False)
        if not is_primary and not product.images.exists():
            is_primary = True  # أول صورة بتبقى الأساسية أوتوماتيك
        image = serializer.save(product=product, is_primary=is_primary)
        return Response(ProductImageSerializer(image, context={"request": request}).data, status=status.HTTP_201_CREATED)

    def patch(self, request, pk, image_id):
        """تعديل صورة: تخليها أساسية، أو تغيير وصفها أو ترتيبها."""
        product = self.get_product(request, pk)
        image = product.images.filter(pk=image_id).first()
        if image is None:
            return Response({"detail": "مفيش صورة بالرقم ده."}, status=status.HTTP_404_NOT_FOUND)
        serializer = ProductImageSerializer(image, data=request.data, partial=True, context={"request": request})
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(ProductImageSerializer(image, context={"request": request}).data)

    def delete(self, request, pk, image_id):
        product = self.get_product(request, pk)
        image = product.images.filter(pk=image_id).first()
        if image is None:
            return Response({"detail": "مفيش صورة بالرقم ده."}, status=status.HTTP_404_NOT_FOUND)
        was_primary = image.is_primary
        image.delete()
        if was_primary:
            nxt = product.images.first()
            if nxt:
                nxt.is_primary = True
                nxt.save(update_fields=["is_primary"])
        return Response(status=status.HTTP_204_NO_CONTENT)
