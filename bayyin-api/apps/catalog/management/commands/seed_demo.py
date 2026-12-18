"""بيانات تجريبية بسيطة تشوفين بيها الـ API شغال: بائع، متجر، ومنتجين."""
from decimal import Decimal

from django.core.management.base import BaseCommand
from django.db import transaction

from apps.accounts.models import User
from apps.catalog.models import Category, Product, ProductColor
from apps.stores.models import Store


class Command(BaseCommand):
    help = "يعمل بائع ومتجر ومنتجين تجريبيين (آمن يتشغل أكتر من مرة)."

    @transaction.atomic
    def handle(self, *args, **options):
        seller, created = User.objects.get_or_create(
            email="seller@bayyin.test",
            defaults={"full_name": "بائع تجريبي", "role": User.Role.SELLER, "phone": "+201000000001"},
        )
        if created:
            seller.set_password("DemoPass!23")
            seller.save()

        store, _ = Store.objects.get_or_create(
            owner=seller,
            defaults={
                "name": "متجر تك نوفا",
                "seller_type": Store.SellerType.SHOP,
                "city": "cairo",
                "description": "إلكترونيات بسعر واضح وشامل الشحن.",
            },
        )

        customer, created = User.objects.get_or_create(
            email="buyer@bayyin.test",
            defaults={"full_name": "عميل تجريبي", "role": User.Role.CUSTOMER, "phone": "+201000000002"},
        )
        if created:
            customer.set_password("DemoPass!23")
            customer.save()

        electronics = Category.objects.get(slug="electronics")
        home = Category.objects.get(slug="home")
        demo_products = [
            ("سماعات بلوتوث لاسلكية", electronics, "1299.00", "0.00", 3, ["أسود", "أبيض", "كحلي"]),
            ("مصباح مكتب خشبي", home, "620.00", "45.00", 5, ["خشبي", "أبيض"]),
        ]
        for name, category, price, shipping, stock, colors in demo_products:
            product, created = Product.objects.get_or_create(
                store=store,
                name=name,
                defaults={
                    "category": category,
                    "price": Decimal(price),
                    "shipping_price": Decimal(shipping),
                    "stock": stock,
                    "description": "منتج تجريبي بسعر نهائي معلن.",
                },
            )
            if created:
                for position, color in enumerate(colors):
                    ProductColor.objects.get_or_create(product=product, name=color, defaults={"position": position})

        self.stdout.write(self.style.SUCCESS("اتعملت بيانات تجريبية."))
        self.stdout.write("بائع:  seller@bayyin.test / DemoPass!23")
        self.stdout.write("عميل:  buyer@bayyin.test / DemoPass!23")
        self.stdout.write(f"المتجر: {store.name} ({store.slug})")
