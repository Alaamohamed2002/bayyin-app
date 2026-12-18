"""أدوات مساعدة للاختبارات."""
from decimal import Decimal

from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.catalog.models import Category, Product, ProductColor
from apps.stores.models import Store


def make_user(email="buyer@example.com", password="Str0ngPass!23", role=User.Role.CUSTOMER, **extra):
    extra.setdefault("full_name", "مستخدم تجريبي")
    return User.objects.create_user(email=email, password=password, role=role, **extra)


def make_store(owner, name="متجر تجريبي", city="asyut", **extra):
    return Store.objects.create(owner=owner, name=name, city=city, **extra)


def make_product(store, name="منتج تجريبي", price="100.00", shipping="20.00", stock=10, colors=None, **extra):
    category = extra.pop("category", None) or Category.objects.first() or Category.objects.create(
        name="إلكترونيات", slug="electronics", position=1
    )
    product = Product.objects.create(
        store=store,
        category=category,
        name=name,
        price=Decimal(price),
        shipping_price=Decimal(shipping),
        stock=stock,
        **extra,
    )
    for position, color in enumerate(colors or []):
        ProductColor.objects.create(product=product, name=color, position=position)
    return product


def api_client_for(user):
    client = APIClient()
    client.force_authenticate(user=user)
    return client
