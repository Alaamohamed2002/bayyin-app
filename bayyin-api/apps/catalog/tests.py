import tempfile
from decimal import Decimal
from io import BytesIO

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from PIL import Image
from rest_framework import status

from apps.accounts.models import User
from apps.catalog.models import Category, Product, ProductColor, ProductImage
from apps.common.testing import api_client_for, make_product, make_store, make_user


def sample_image(name="photo.jpg", size=(20, 20)):
    buffer = BytesIO()
    Image.new("RGB", size, (200, 30, 30)).save(buffer, format="JPEG")
    return SimpleUploadedFile(name, buffer.getvalue(), content_type="image/jpeg")


class ProductWriteTests(TestCase):
    def setUp(self):
        self.seller = make_user("seller@example.com", role=User.Role.SELLER)
        self.store = make_store(self.seller, name="متجر تك نوفا")
        self.client_seller = api_client_for(self.seller)
        self.category = Category.objects.get(slug="electronics")

    def test_seller_creates_product_with_colors_and_final_price(self):
        response = self.client_seller.post(
            "/api/seller/products/",
            {
                "name": "سماعات بلوتوث لاسلكية",
                "category": self.category.id,
                "description": "بطارية 40 ساعة",
                "price": "1299.00",
                "shipping_price": "0.00",
                "stock": 3,
                "colors": ["أسود", "أبيض"],
            },
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.data)
        product = Product.objects.get(pk=response.data["id"])
        self.assertEqual(product.store, self.store)
        self.assertEqual(product.final_price, Decimal("1299.00"))
        self.assertEqual(product.colors.count(), 2)

    def test_final_price_includes_shipping(self):
        product = make_product(self.store, price="1899.00", shipping="60.00")
        response = api_client_for(None).get(f"/api/products/{product.id}/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(Decimal(response.data["final_price"]), Decimal("1959.00"))
        self.assertEqual(Decimal(response.data["price"]), Decimal("1899.00"))
        self.assertEqual(Decimal(response.data["shipping_price"]), Decimal("60.00"))

    def test_customer_cannot_create_product(self):
        customer = make_user("c@example.com")
        response = api_client_for(customer).post(
            "/api/seller/products/",
            {"name": "منتج", "category": self.category.id, "price": "10", "shipping_price": "0", "stock": 1},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_seller_without_store_cannot_create_product(self):
        seller2 = make_user("s2@example.com", role=User.Role.SELLER)
        response = api_client_for(seller2).post(
            "/api/seller/products/",
            {"name": "منتج", "category": self.category.id, "price": "10", "shipping_price": "0", "stock": 1},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_seller_cannot_edit_other_sellers_product(self):
        other_seller = make_user("other@example.com", role=User.Role.SELLER)
        other_store = make_store(other_seller, name="متجر تاني")
        product = make_product(other_store, name="منتج مش بتاعي")
        response = self.client_seller.patch(
            f"/api/seller/products/{product.id}/", {"price": "1.00"}, format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
        product.refresh_from_db()
        self.assertEqual(product.price, Decimal("100.00"))

    def test_price_below_one_rejected(self):
        response = self.client_seller.post(
            "/api/seller/products/",
            {"name": "منتج رخيص", "category": self.category.id, "price": "0", "shipping_price": "0", "stock": 1},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_negative_shipping_rejected(self):
        response = self.client_seller.post(
            "/api/seller/products/",
            {"name": "منتج غريب", "category": self.category.id, "price": "10", "shipping_price": "-5", "stock": 1},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_soft_delete_hides_product(self):
        product = make_product(self.store, name="منتج هيتمسح")
        response = self.client_seller.delete(f"/api/seller/products/{product.id}/")
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        product.refresh_from_db()
        self.assertFalse(product.is_active)
        self.assertTrue(Product.objects.filter(pk=product.pk).exists())


class ProductBrowseTests(TestCase):
    def setUp(self):
        self.seller = make_user("seller@example.com", role=User.Role.SELLER)
        self.store = make_store(self.seller, name="متجر تك نوفا", city="cairo")
        self.client = api_client_for(None)
        self.electronics = Category.objects.get(slug="electronics")
        self.fashion = Category.objects.get(slug="fashion")
        self.headphones = make_product(
            self.store, name="سماعات بلوتوث", price="1299", shipping="0", category=self.electronics
        )
        self.shoes = make_product(
            self.store, name="حذاء رياضي", price="1899", shipping="60", category=self.fashion
        )

    def test_list_returns_active_products(self):
        response = self.client.get("/api/products/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 2)

    def test_inactive_product_hidden(self):
        self.shoes.is_active = False
        self.shoes.save(update_fields=["is_active"])
        response = self.client.get("/api/products/")
        self.assertEqual(response.data["count"], 1)

    def test_inactive_store_products_hidden(self):
        self.store.is_active = False
        self.store.save(update_fields=["is_active"])
        response = self.client.get("/api/products/")
        self.assertEqual(response.data["count"], 0)

    def test_filter_by_category(self):
        response = self.client.get("/api/products/", {"category": "fashion"})
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(response.data["results"][0]["name"], "حذاء رياضي")

    def test_search_by_product_and_store_name(self):
        by_product = self.client.get("/api/products/", {"search": "سماعات"})
        self.assertEqual(by_product.data["count"], 1)
        by_store = self.client.get("/api/products/", {"search": "تك نوفا"})
        self.assertEqual(by_store.data["count"], 2)

    def test_sort_by_final_price(self):
        low = self.client.get("/api/products/", {"sort": "price_low"})
        names = [item["name"] for item in low.data["results"]]
        self.assertEqual(names[0], "سماعات بلوتوث")  # 1299 + 0
        high = self.client.get("/api/products/", {"sort": "price_high"})
        self.assertEqual(high.data["results"][0]["name"], "حذاء رياضي")  # 1899 + 60

    def test_in_stock_filter(self):
        self.headphones.stock = 0
        self.headphones.save(update_fields=["stock"])
        response = self.client.get("/api/products/", {"in_stock": "1"})
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(response.data["results"][0]["name"], "حذاء رياضي")


@override_settings(MEDIA_ROOT=tempfile.mkdtemp())
class ProductImageTests(TestCase):
    def setUp(self):
        self.seller = make_user("seller@example.com", role=User.Role.SELLER)
        self.store = make_store(self.seller)
        self.product = make_product(self.store, name="مصباح مكتب")
        self.client_seller = api_client_for(self.seller)

    def upload(self, name="photo.jpg", primary=False):
        return self.client_seller.post(
            f"/api/seller/products/{self.product.id}/images/",
            {"image": sample_image(name), "is_primary": primary, "alt_text": "صورة المنتج"},
            format="multipart",
        )

    def test_first_image_becomes_primary(self):
        response = self.upload()
        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.data)
        image = ProductImage.objects.get(pk=response.data["id"])
        self.assertTrue(image.is_primary)

    def test_new_primary_demotes_the_old_one(self):
        first = self.upload("one.jpg")
        second = self.upload("two.jpg", primary=True)
        self.assertEqual(second.status_code, status.HTTP_201_CREATED, second.data)
        self.assertFalse(ProductImage.objects.get(pk=first.data["id"]).is_primary)
        self.assertTrue(ProductImage.objects.get(pk=second.data["id"]).is_primary)

    def test_max_six_images(self):
        for index in range(6):
            response = self.upload(f"p{index}.jpg")
            self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        seventh = self.upload("p7.jpg")
        self.assertEqual(seventh.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(ProductImage.objects.filter(product=self.product).count(), 6)

    def test_other_seller_cannot_upload(self):
        other = make_user("other@example.com", role=User.Role.SELLER)
        make_store(other, name="متجر تاني")
        response = api_client_for(other).post(
            f"/api/seller/products/{self.product.id}/images/",
            {"image": sample_image()},
            format="multipart",
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_delete_primary_promotes_next_image(self):
        first = self.upload("one.jpg")
        second = self.upload("two.jpg")
        response = self.client_seller.delete(
            f"/api/seller/products/{self.product.id}/images/{first.data['id']}/"
        )
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertTrue(ProductImage.objects.get(pk=second.data["id"]).is_primary)


@override_settings(MEDIA_ROOT=tempfile.mkdtemp())
class ProductImageProcessingTests(TestCase):
    def setUp(self):
        self.seller = make_user("seller@example.com", role=User.Role.SELLER)
        self.store = make_store(self.seller)
        self.product = make_product(self.store, name="سماعات")
        self.client_seller = api_client_for(self.seller)

    def upload(self, image):
        return self.client_seller.post(
            f"/api/seller/products/{self.product.id}/images/", {"image": image}, format="multipart"
        )

    def test_upload_is_converted_to_webp_with_thumbnail(self):
        response = self.upload(sample_image(size=(600, 400)))
        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.data)
        image = ProductImage.objects.get(pk=response.data["id"])
        self.assertTrue(image.image.name.endswith(".webp"))
        self.assertTrue(image.thumb.name.endswith(".webp"))
        self.assertEqual((image.width, image.height), (600, 400))
        self.assertEqual(response.data["width"], 600)
        self.assertIn("/media/", response.data["url"])
        self.assertIn("thumb", response.data["thumb_url"])

    def test_large_image_is_scaled_down(self):
        response = self.upload(sample_image(size=(3000, 2000)))
        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.data)
        image = ProductImage.objects.get(pk=response.data["id"])
        self.assertEqual(image.width, 1400)
        self.assertLessEqual(image.height, 934)
        thumb = Image.open(image.thumb.path)
        self.assertLessEqual(max(thumb.size), 480)

    def test_thumbnail_file_is_smaller_than_main(self):
        response = self.upload(sample_image(size=(1600, 1200)))
        image = ProductImage.objects.get(pk=response.data["id"])
        self.assertLess(image.thumb.size, image.image.size)

    def test_non_image_file_rejected(self):
        bad = SimpleUploadedFile("notes.pdf", b"%PDF-1.4 not an image", content_type="application/pdf")
        response = self.upload(bad)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(ProductImage.objects.filter(product=self.product).count(), 0)

    def test_patch_can_change_primary_image(self):
        first = self.upload(sample_image("one.jpg"))
        second = self.upload(sample_image("two.jpg"))
        response = self.client_seller.patch(
            f"/api/seller/products/{self.product.id}/images/{second.data['id']}/",
            {"is_primary": True, "alt_text": "صورة تانية"},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)
        self.assertTrue(ProductImage.objects.get(pk=second.data["id"]).is_primary)
        self.assertFalse(ProductImage.objects.get(pk=first.data["id"]).is_primary)
        self.assertEqual(response.data["alt_text"], "صورة تانية")

    def test_public_product_returns_primary_image_object(self):
        self.upload(sample_image())
        response = api_client_for(None).get(f"/api/products/{self.product.id}/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        primary = response.data["primary_image"]
        self.assertIsNotNone(primary)
        self.assertIn("url", primary)
        self.assertIn("thumb_url", primary)
        self.assertEqual(response.data["images_count"], 1)


class ArabicSearchTests(TestCase):
    def setUp(self):
        self.seller = make_user("seller@example.com", role=User.Role.SELLER)
        self.store = make_store(self.seller, name="متجر تك نوفا")
        self.client = api_client_for(None)
        self.electronics = Category.objects.get(slug="electronics")
        self.fashion = Category.objects.get(slug="fashion")
        self.home = Category.objects.get(slug="home")
        self.shoes = make_product(self.store, name="أحذية رياضية جري", category=self.fashion)
        self.lamp = make_product(self.store, name="مصباح مكتب خشبي", category=self.home)
        self.necklace = make_product(self.store, name="قلادة فضية", category=self.fashion)
        self.headphones = make_product(self.store, name="سماعات بلوتوث", category=self.electronics)

    def search(self, term):
        response = self.client.get("/api/products/", {"search": term})
        self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)
        return [item["name"] for item in response.data["results"]]

    def test_hamza_alef_forms_match(self):
        self.assertEqual(self.search("احذية رياضية"), ["أحذية رياضية جري"])

    def test_diacritics_ignored(self):
        self.assertEqual(self.search("مِصْبَاح"), ["مصباح مكتب خشبي"])

    def test_ta_marbuta_matches_ha(self):
        self.assertEqual(self.search("قلاده"), ["قلادة فضية"])

    def test_definite_article_stripped(self):
        self.assertEqual(self.search("الاحذية"), ["أحذية رياضية جري"])

    def test_broken_plural_found_through_skeleton(self):
        # «مصابيح» مش جزء من «مصباح»، فالبحث العادي مبيوصلش؛ الهيكل بيوصل
        self.assertEqual(self.search("مصابيح"), ["مصباح مكتب خشبي"])

    def test_tatweel_and_extra_spaces_ignored(self):
        self.assertEqual(self.search("  سمـــاعات   بلوتوث "), ["سماعات بلوتوث"])

    def test_store_name_still_searchable(self):
        self.assertEqual(len(self.search("تك نوفا")), 4)

    def test_no_false_positive_on_exact_term(self):
        self.assertEqual(self.search("مصباح"), ["مصباح مكتب خشبي"])

    def test_unmatched_term_returns_nothing(self):
        self.assertEqual(self.search("تلاجة"), [])
