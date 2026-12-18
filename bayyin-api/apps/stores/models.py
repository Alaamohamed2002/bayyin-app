"""المتجر: بيملكه مستخدم واحد (بائع)، وبيكون فرد أو محل."""
from django.conf import settings
from django.db import models
from django.utils.text import slugify

from apps.common.choices import GOVERNORATES


def arabic_slugify(value: str) -> str:
    """slug من اسم عربي: بيسيب الحروف العربية وبيحوّل المسافات لشرطات."""
    cleaned = slugify(value, allow_unicode=True)
    return cleaned or "store"


class Store(models.Model):
    class SellerType(models.TextChoices):
        INDIVIDUAL = "individual", "فرد"
        SHOP = "shop", "محل"

    owner = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="store",
        verbose_name="صاحب المتجر",
    )
    name = models.CharField("اسم المتجر", max_length=120)
    slug = models.SlugField("الرابط", max_length=140, unique=True, allow_unicode=True)
    seller_type = models.CharField("النوع", max_length=10, choices=SellerType.choices, default=SellerType.INDIVIDUAL)
    city = models.CharField("المحافظة", max_length=30, choices=GOVERNORATES)
    description = models.TextField("نبذة", blank=True)
    phone = models.CharField("رقم التواصل", max_length=20, blank=True)
    logo = models.ImageField("اللوجو", upload_to="stores/logos/", blank=True, null=True)
    is_active = models.BooleanField("ظاهر في السوق", default=True)

    # التقييم بيتحسب من تقييمات العملاء الحقيقية (لسه مش موجودة)،
    # فالقيم دي بتفضل صفر لحد ما تتضاف مراجعات. مفيش أرقام مكتوبة بالإيد.
    rating_average = models.DecimalField("متوسط التقييم", max_digits=3, decimal_places=2, default=0)
    rating_count = models.PositiveIntegerField("عدد التقييمات", default=0)

    created_at = models.DateTimeField("اتعمل", auto_now_add=True)
    updated_at = models.DateTimeField("اتعدّل", auto_now=True)

    class Meta:
        verbose_name = "متجر"
        verbose_name_plural = "المتاجر"
        ordering = ["name"]

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            base = arabic_slugify(self.name)
            slug = base
            counter = 2
            while Store.objects.filter(slug=slug).exclude(pk=self.pk).exists():
                slug = f"{base}-{counter}"
                counter += 1
            self.slug = slug
        super().save(*args, **kwargs)

    @property
    def products_count(self) -> int:
        return self.products.filter(is_active=True).count()
