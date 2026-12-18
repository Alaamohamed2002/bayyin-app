import tempfile
from decimal import Decimal
from io import BytesIO

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from PIL import Image
from rest_framework import status

from apps.accounts.models import User
from apps.catalog.models import Category
from apps.common.testing import api_client_for, make_product, make_store, make_user
from .models import Store


class StoreTests(TestCase):
    def setUp(self):
        self.seller = make_user("seller@example.com", role=User.Role.SELLER, full_name="بائع")
        self.customer = make_user("customer@example.com", full_name="عميل")
        self.seller_client = api_client_for(self.seller)
        self.customer_client = api_client_for(self.customer)

    def test_seller_can_create_store(self):
        response = self.seller_client.post(
            "/api/seller/store/",
            {
                "name": "متجر تك نوفا",
                "seller_type": "shop",
                "city": "cairo",
                "description": "إلكترونيات بسعر واضح",
                "phone": "01012345678",
            },
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.data)
        self.assertEqual(response.data["name"], "متجر تك نوفا")
        self.assertEqual(response.data["seller_type_label"], "محل")
        self.assertEqual(response.data["city_label"], "القاهرة")
        self.assertTrue(response.data["slug"])
        self.assertEqual(Store.objects.count(), 1)

    def test_customer_cannot_create_store(self):
        response = self.customer_client.post(
            "/api/seller/store/", {"name": "متجر", "city": "cairo"}, format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(Store.objects.count(), 0)

    def test_second_store_rejected(self):
        make_store(self.seller, name="المتجر الأول")
        response = self.seller_client.post(
            "/api/seller/store/", {"name": "المتجر التاني", "city": "cairo"}, format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_duplicate_store_name_rejected(self):
        other = make_user("other@example.com", role=User.Role.SELLER)
        make_store(other, name="جلود النيل")
        response = self.seller_client.post(
            "/api/seller/store/", {"name": "جلود النيل", "city": "minya"}, format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("name", response.data)

    def test_my_store_404_before_creation(self):
        response = self.seller_client.get("/api/seller/store/")
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_seller_can_update_own_store(self):
        store = make_store(self.seller, name="متجر قديم")
        response = self.seller_client.patch(
            "/api/seller/store/", {"name": "متجر جديد", "seller_type": "individual"}, format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)
        store.refresh_from_db()
        self.assertEqual(store.name, "متجر جديد")
        self.assertEqual(store.seller_type, "individual")

    def test_public_store_list_and_detail(self):
        store = make_store(self.seller, name="لمسة جمال", city="sohag")
        listing = self.customer_client.get("/api/stores/")
        self.assertEqual(listing.status_code, status.HTTP_200_OK)
        self.assertEqual(len(listing.data["results"]), 1)
        detail = self.customer_client.get(f"/api/stores/{store.slug}/")
        self.assertEqual(detail.status_code, status.HTTP_200_OK)
        self.assertEqual(detail.data["name"], "لمسة جمال")

    def test_inactive_store_hidden_from_public_list(self):
        store = make_store(self.seller, name="متجر مقفول", is_active=False)
        listing = self.customer_client.get("/api/stores/")
        self.assertEqual(len(listing.data["results"]), 0)
        detail = self.customer_client.get(f"/api/stores/{store.slug}/")
        self.assertEqual(detail.status_code, status.HTTP_404_NOT_FOUND)

    def test_store_name_gets_unique_slug(self):
        other = make_user("other2@example.com", role=User.Role.SELLER)
        first = make_store(other, name="نفس الاسم")
        second = Store.objects.create(owner=self.seller, name="نفس الاسم", city="cairo")
        self.assertNotEqual(first.slug, second.slug)


@override_settings(MEDIA_ROOT=tempfile.mkdtemp())
class StoreLogoTests(TestCase):
    def setUp(self):
        self.seller = make_user("seller@example.com", role=User.Role.SELLER)
        self.store = make_store(self.seller, name="متجر تك نوفا")
        self.client_seller = api_client_for(self.seller)

    def logo(self):
        buffer = BytesIO()
        Image.new("RGB", (200, 200), (11, 61, 46)).save(buffer, format="PNG")
        return SimpleUploadedFile("logo.png", buffer.getvalue(), content_type="image/png")

    def test_seller_uploads_logo(self):
        response = self.client_seller.post("/api/seller/store/logo/", {"logo": self.logo()}, format="multipart")
        self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)
        self.assertIsNotNone(response.data["logo_url"])
        self.store.refresh_from_db()
        self.assertTrue(self.store.logo)

    def test_logo_appears_in_public_store(self):
        self.client_seller.post("/api/seller/store/logo/", {"logo": self.logo()}, format="multipart")
        public = api_client_for(None).get(f"/api/stores/{self.store.slug}/")
        self.assertIn("/media/", public.data["logo_url"])

    def test_customer_cannot_upload_logo(self):
        customer = make_user("c@example.com")
        response = api_client_for(customer).post(
            "/api/seller/store/logo/", {"logo": self.logo()}, format="multipart"
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_logo_can_be_removed(self):
        self.client_seller.post("/api/seller/store/logo/", {"logo": self.logo()}, format="multipart")
        response = self.client_seller.delete("/api/seller/store/logo/")
        self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)
        self.assertIsNone(response.data["logo_url"])


class StorePageTests(TestCase):
    def setUp(self):
        self.seller = make_user("seller@example.com", role=User.Role.SELLER, full_name="نور إبراهيم")
        self.store = make_store(self.seller, name="متجر تك نوفا", city="cairo", phone="01112223344", description="إلكترونيات")
        self.client = api_client_for(None)
        self.electronics = Category.objects.get(slug="electronics")
        self.home = Category.objects.get(slug="home")
        make_product(self.store, name="سماعات", price="1299", shipping="0", category=self.electronics)
        make_product(self.store, name="مصباح", price="620", shipping="45", category=self.home)
        hidden = make_product(self.store, name="منتج مخفي", price="100", shipping="10", category=self.home)
        hidden.is_active = False
        hidden.save(update_fields=["is_active"])

    def test_store_detail_carries_page_data(self):
        response = self.client.get(f"/api/stores/{self.store.slug}/")
        self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)
        self.assertEqual(response.data["products_count"], 2)
        self.assertEqual(response.data["owner_name"], "نور إبراهيم")
        self.assertEqual(response.data["phone"], "01112223344")
        self.assertEqual(Decimal(response.data["min_final_price"]), Decimal("665.00"))  # 620 + 45 شحن
        self.assertEqual(Decimal(response.data["max_final_price"]), Decimal("1299.00"))
        slugs = sorted(item["slug"] for item in response.data["categories"])
        self.assertEqual(slugs, ["electronics", "home"])

    def test_store_products_lists_only_that_store(self):
        other_seller = make_user("other@example.com", role=User.Role.SELLER)
        other_store = make_store(other_seller, name="متجر تاني")
        make_product(other_store, name="حقيبة")
        response = self.client.get(f"/api/stores/{self.store.slug}/products/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 2)
        names = [item["name"] for item in response.data["results"]]
        self.assertNotIn("منتج مخفي", names)
        self.assertNotIn("حقيبة", names)

    def test_store_products_sorted_by_final_price(self):
        response = self.client.get(f"/api/stores/{self.store.slug}/products/", {"sort": "price_low"})
        self.assertEqual([item["name"] for item in response.data["results"]], ["مصباح", "سماعات"])

    def test_inactive_store_products_404(self):
        self.store.is_active = False
        self.store.save(update_fields=["is_active"])
        response = self.client.get(f"/api/stores/{self.store.slug}/products/")
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
