"""الكتالوج: تصنيفات، منتجات، صور، وألوان. السعر النهائي = السعر + الشحن."""
from decimal import Decimal

from django.core.validators import MinValueValidator
from django.db import models
from django.utils.text import slugify

from apps.catalog.images import process_upload
from apps.common.arabic import arabic_skeleton, build_search_text
from apps.common.validators import validate_product_image
from apps.stores.models import Store


class Category(models.Model):
    name = models.CharField("اسم التصنيف", max_length=60, unique=True)
    slug = models.SlugField("الرابط", max_length=70, unique=True, allow_unicode=True)
    position = models.PositiveSmallIntegerField("الترتيب", default=0)

    class Meta:
        verbose_name = "تصنيف"
        verbose_name_plural = "التصنيفات"
        ordering = ["position", "name"]

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name, allow_unicode=True)
        super().save(*args, **kwargs)


class Product(models.Model):
    store = models.ForeignKey(Store, on_delete=models.CASCADE, related_name="products", verbose_name="المتجر")
    category = models.ForeignKey(
        Category, on_delete=models.PROTECT, related_name="products", verbose_name="التصنيف"
    )
    name = models.CharField("اسم المنتج", max_length=160)
    slug = models.SlugField("الرابط", max_length=190, allow_unicode=True)
    description = models.TextField("الوصف", blank=True)
    price = models.DecimalField(
        "السعر", max_digits=10, decimal_places=2, validators=[MinValueValidator(Decimal("1"))]
    )
    shipping_price = models.DecimalField(
        "الشحن", max_digits=10, decimal_places=2, default=Decimal("0"),
        validators=[MinValueValidator(Decimal("0"))],
    )
    stock = models.PositiveIntegerField("المخزون", default=0)
    is_active = models.BooleanField("معروض", default=True)
    # نص البحث المطبَّع: بيتحدّث مع كل حفظ، عشان البحث يشتغل مع اختلاف رسم الحروف
    search_text = models.TextField("نص البحث", blank=True, editable=False)
    search_skeleton = models.TextField("هيكل البحث", blank=True, editable=False)
    created_at = models.DateTimeField("اتضاف", auto_now_add=True)
    updated_at = models.DateTimeField("اتعدّل", auto_now=True)

    class Meta:
        verbose_name = "منتج"
        verbose_name_plural = "المنتجات"
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(fields=["store", "slug"], name="unique_product_slug_per_store"),
        ]

    def __str__(self):
        return f"{self.name} — {self.store.name}"

    def save(self, *args, **kwargs):
        if not self.slug:
            base = slugify(self.name, allow_unicode=True) or "product"
            slug = base
            counter = 2
            while Product.objects.filter(store=self.store, slug=slug).exclude(pk=self.pk).exists():
                slug = f"{base}-{counter}"
                counter += 1
            self.slug = slug
        self.refresh_search_text()
        super().save(*args, **kwargs)

    def refresh_search_text(self):
        """يبني نص البحث من اسم المنتج ووصفه والمتجر والتصنيف."""
        parts = [self.name, self.description]
        if self.store_id:
            parts.append(self.store.name)
        if self.category_id:
            parts.append(self.category.name)
        text = build_search_text(*parts)
        self.search_text = text
        self.search_skeleton = arabic_skeleton(text)

    @property
    def final_price(self) -> Decimal:
        """السعر اللي العميل بيشوفه ويدفعه: شامل الشحن."""
        return (self.price or Decimal("0")) + (self.shipping_price or Decimal("0"))

    @property
    def in_stock(self) -> bool:
        return self.stock > 0

    @property
    def low_stock(self) -> bool:
        return 0 < self.stock <= 3


class ProductImage(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="images", verbose_name="المنتج")
    image = models.ImageField("الصورة", upload_to="products/%Y/%m/", validators=[validate_product_image])
    # بتتولد أوتوماتيك من الصورة الأصلية: WebP مصغّرة لكروت السوق
    thumb = models.ImageField("الصورة المصغّرة", upload_to="products/%Y/%m/thumbs/", blank=True, null=True)
    width = models.PositiveIntegerField("العرض", default=0)
    height = models.PositiveIntegerField("الطول", default=0)
    alt_text = models.CharField("وصف الصورة", max_length=160, blank=True)
    position = models.PositiveSmallIntegerField("الترتيب", default=0)
    is_primary = models.BooleanField("الصورة الأساسية", default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "صورة منتج"
        verbose_name_plural = "صور المنتجات"
        ordering = ["-is_primary", "position", "id"]

    def __str__(self):
        return f"صورة {self.product.name}"

    def save(self, *args, **kwargs):
        # أي صورة جديدة بتتحوّل WebP وبيتعملها مصغّرة قبل التخزين
        if self.image and not getattr(self.image, "_committed", True):
            main, thumb, width, height = process_upload(self.image)
            stem = self.image.name.rsplit("/", 1)[-1].rsplit(".", 1)[0][:70]
            self.image.save(f"{stem}.webp", main, save=False)
            self.thumb.save(f"{stem}-thumb.webp", thumb, save=False)
            self.width = width
            self.height = height
        super().save(*args, **kwargs)
        if self.is_primary:
            ProductImage.objects.filter(product=self.product).exclude(pk=self.pk).update(is_primary=False)

    @property
    def aspect_ratio(self) -> float:
        if not self.height:
            return 1.0
        return round(self.width / self.height, 3)


class ProductColor(models.Model):
    """ألوان المنتج المتاحة (اللي العميل بيختار منها)."""

    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="colors", verbose_name="المنتج")
    name = models.CharField("اللون", max_length=40)
    position = models.PositiveSmallIntegerField("الترتيب", default=0)

    class Meta:
        verbose_name = "لون"
        verbose_name_plural = "الألوان"
        ordering = ["position", "id"]
        constraints = [models.UniqueConstraint(fields=["product", "name"], name="unique_color_per_product")]

    def __str__(self):
        return f"{self.name} ({self.product.name})"
