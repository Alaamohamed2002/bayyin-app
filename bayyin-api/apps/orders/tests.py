from decimal import Decimal

from django.test import TestCase, override_settings
from rest_framework import status

from apps.accounts.models import User
from apps.common.testing import api_client_for, make_product, make_store, make_user
from .models import Order, OrderItem


class OrderTestCase(TestCase):
    def setUp(self):
        self.customer = make_user("buyer@example.com", full_name="آلاء محمد", phone="01012345678")
        self.customer_client = api_client_for(self.customer)
        self.seller = make_user("seller@example.com", role=User.Role.SELLER, full_name="بائع")
        self.store = make_store(self.seller, name="متجر تك نوفا")
        self.seller_client = api_client_for(self.seller)
        self.headphones = make_product(
            self.store, name="سماعات بلوتوث", price="1299.00", shipping="0.00", stock=5,
            colors=["أسود", "أبيض"],
        )
        self.shoes = make_product(
            self.store, name="حذاء رياضي", price="1899.00", shipping="60.00", stock=10
        )

    def shipping_payload(self, **extra):
        payload = {
            "shipping_name": "آلاء محمد",
            "shipping_phone": "01012345678",
            "city": "asyut",
            "address": "شارع الجمهورية، جنب مسجد النور",
        }
        payload.update(extra)
        return payload

    def place(self, items, key=None, **extra):
        headers = {"HTTP_IDEMPOTENCY_KEY": key} if key else {}
        return self.customer_client.post(
            "/api/orders/place/", {"items": items, **self.shipping_payload(**extra)}, format="json", **headers
        )


class PlaceOrderTests(OrderTestCase):
    def test_order_totals_and_stock(self):
        response = self.place([
            {"product_id": self.headphones.id, "quantity": 2, "color": "أسود"},
            {"product_id": self.shoes.id, "quantity": 1},
        ])
        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.data)
        order_data = response.data["orders"][0]
        # 1299×2 = 2598 + 1899 = 4497، والشحن 0 + 60 = 60
        self.assertEqual(Decimal(order_data["items_subtotal"]), Decimal("4497.00"))
        self.assertEqual(Decimal(order_data["shipping_total"]), Decimal("60.00"))
        self.assertEqual(Decimal(order_data["total"]), Decimal("4557.00"))
        self.assertEqual(order_data["items_count"], 3)

        self.headphones.refresh_from_db()
        self.shoes.refresh_from_db()
        self.assertEqual(self.headphones.stock, 3)
        self.assertEqual(self.shoes.stock, 9)

    def test_shipping_charged_once_per_product_not_per_piece(self):
        response = self.place([{"product_id": self.shoes.id, "quantity": 3}])
        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.data)
        order_data = response.data["orders"][0]
        self.assertEqual(Decimal(order_data["shipping_total"]), Decimal("60.00"))
        self.assertEqual(Decimal(order_data["total"]), Decimal("5757.00"))  # 1899×3 + 60 شحن

    def test_duplicate_lines_are_merged(self):
        response = self.place([
            {"product_id": self.headphones.id, "quantity": 1, "color": "أسود"},
            {"product_id": self.headphones.id, "quantity": 2, "color": "أسود"},
        ])
        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.data)
        order = Order.objects.get(code=response.data["orders"][0]["code"])
        self.assertEqual(order.items.count(), 1)
        self.assertEqual(order.items.first().quantity, 3)

    def test_insufficient_stock_rejects_whole_order(self):
        response = self.place([{"product_id": self.headphones.id, "quantity": 6}])
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(Order.objects.count(), 0)
        self.headphones.refresh_from_db()
        self.assertEqual(self.headphones.stock, 5)

    def test_invalid_color_rejected(self):
        response = self.place([{"product_id": self.headphones.id, "quantity": 1, "color": "أحمر"}])
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(Order.objects.count(), 0)

    def test_order_requires_login(self):
        response = api_client_for(None).post(
            "/api/orders/place/",
            {"items": [{"product_id": self.shoes.id, "quantity": 1}], **self.shipping_payload()},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_empty_cart_rejected(self):
        response = self.place([])
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_short_address_rejected(self):
        response = self.place([{"product_id": self.shoes.id, "quantity": 1}], address="بيتنا")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_bad_phone_rejected(self):
        response = self.place([{"product_id": self.shoes.id, "quantity": 1}], shipping_phone="123")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_unknown_product_rejected(self):
        response = self.place([{"product_id": 999999, "quantity": 1}])
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_inactive_product_rejected(self):
        self.shoes.is_active = False
        self.shoes.save(update_fields=["is_active"])
        response = self.place([{"product_id": self.shoes.id, "quantity": 1}])
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_cod_is_default_payment_method(self):
        response = self.place([{"product_id": self.shoes.id, "quantity": 1}])
        order = Order.objects.get(code=response.data["orders"][0]["code"])
        self.assertEqual(order.payment_method, Order.PaymentMethod.COD)
        self.assertEqual(order.payment_status, Order.PaymentStatus.UNPAID)

    def test_online_payment_rejected_while_disabled(self):
        response = self.place([{"product_id": self.shoes.id, "quantity": 1}], payment_method="online")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("payment_method", response.data)

    def test_order_gets_human_code_and_first_history_row(self):
        response = self.place([{"product_id": self.shoes.id, "quantity": 1}])
        order = Order.objects.get(code=response.data["orders"][0]["code"])
        self.assertTrue(order.code.startswith("BY-"))
        self.assertEqual(len(order.code), 9)
        history = order.history.all()
        self.assertEqual(history.count(), 1)
        self.assertEqual(history.first().to_status, Order.Status.NEW)
        self.assertEqual(history.first().changed_by, self.customer)

    def test_multi_store_cart_splits_into_two_orders(self):
        other_seller = make_user("seller2@example.com", role=User.Role.SELLER)
        other_store = make_store(other_seller, name="جلود النيل", city="minya")
        bag = make_product(other_store, name="حقيبة جلد", price="1150.00", shipping="50.00", stock=4)

        response = self.place([
            {"product_id": self.shoes.id, "quantity": 1},
            {"product_id": bag.id, "quantity": 2},
        ])
        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.data)
        self.assertEqual(len(response.data["orders"]), 2)
        self.assertEqual(Order.objects.count(), 2)
        totals = {order.store.name: order.total for order in Order.objects.all()}
        self.assertEqual(totals["متجر تك نوفا"], Decimal("1959.00"))
        self.assertEqual(totals["جلود النيل"], Decimal("2350.00"))  # 1150×2 + 50

    def test_product_snapshot_kept_after_price_change(self):
        response = self.place([{"product_id": self.shoes.id, "quantity": 1}])
        order = Order.objects.get(code=response.data["orders"][0]["code"])
        self.shoes.price = Decimal("2500.00")
        self.shoes.name = "حذاء جديد"
        self.shoes.save()
        item = order.items.first()
        self.assertEqual(item.unit_price, Decimal("1899.00"))
        self.assertEqual(item.product_name, "حذاء رياضي")


class OrderVisibilityTests(OrderTestCase):
    def setUp(self):
        super().setUp()
        self.order = Order.objects.create(
            customer=self.customer,
            store=self.store,
            shipping_name="آلاء محمد",
            shipping_phone="+201012345678",
            city="asyut",
            address="شارع الجمهورية، جنب مسجد النور",
            total=Decimal("100.00"),
        )
        self.stranger = make_user("stranger@example.com")

    def test_customer_sees_only_own_orders(self):
        response = self.customer_client.get("/api/orders/")
        self.assertEqual(response.data["count"], 1)
        other = api_client_for(self.stranger).get("/api/orders/")
        self.assertEqual(other.data["count"], 0)

    def test_stranger_cannot_open_order(self):
        response = api_client_for(self.stranger).get(f"/api/orders/{self.order.code}/")
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_seller_sees_own_store_orders_only(self):
        other_seller = make_user("seller2@example.com", role=User.Role.SELLER)
        make_store(other_seller, name="متجر تاني")
        response = api_client_for(other_seller).get("/api/seller/orders/")
        self.assertEqual(response.data["count"], 0)
        mine = self.seller_client.get("/api/seller/orders/")
        self.assertEqual(mine.data["count"], 1)
        self.assertEqual(mine.data["results"][0]["code"], self.order.code)

    def test_seller_sees_customer_contact(self):
        response = self.seller_client.get(f"/api/orders/{self.order.code}/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["customer"]["phone"], "+201012345678")
        self.assertEqual(response.data["shipping_phone"], "+201012345678")


class StatusTests(OrderTestCase):
    def setUp(self):
        super().setUp()
        self.order = Order.objects.create(
            customer=self.customer,
            store=self.store,
            shipping_name="آلاء محمد",
            shipping_phone="+201012345678",
            city="asyut",
            address="شارع الجمهورية، جنب مسجد النور",
            total=Decimal("100.00"),
        )

    def set_status(self, new_status, note=""):
        return self.seller_client.post(
            f"/api/seller/orders/{self.order.code}/status/",
            {"status": new_status, "note": note},
            format="json",
        )

    def test_full_happy_path(self):
        for new_status in ["confirmed", "preparing", "shipped", "delivered"]:
            response = self.set_status(new_status)
            self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)
            self.order.refresh_from_db()
            self.assertEqual(self.order.status, new_status)
        self.assertEqual(self.order.history.count(), 4)  # كل انتقال بسجل

    def test_invalid_jump_rejected(self):
        response = self.set_status("delivered")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.order.refresh_from_db()
        self.assertEqual(self.order.status, Order.Status.NEW)

    def test_customer_cannot_change_status(self):
        response = self.customer_client.post(
            f"/api/seller/orders/{self.order.code}/status/", {"status": "confirmed"}, format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_other_seller_cannot_change_status(self):
        other_seller = make_user("seller2@example.com", role=User.Role.SELLER)
        make_store(other_seller, name="متجر تاني")
        response = api_client_for(other_seller).post(
            f"/api/seller/orders/{self.order.code}/status/", {"status": "confirmed"}, format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_cancel_restores_stock(self):
        order = Order.objects.get(pk=self.order.pk)
        OrderItem.objects.create(
            order=order, product=self.shoes, product_name=self.shoes.name,
            unit_price=Decimal("1899.00"), shipping_price=Decimal("60.00"), quantity=2,
        )
        self.shoes.stock = 8
        self.shoes.save(update_fields=["stock"])
        response = self.set_status("cancelled")
        self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)
        self.shoes.refresh_from_db()
        self.assertEqual(self.shoes.stock, 10)

    def test_customer_can_cancel_own_order(self):
        response = self.customer_client.post(f"/api/orders/{self.order.code}/cancel/", {}, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)
        self.order.refresh_from_db()
        self.assertEqual(self.order.status, Order.Status.CANCELLED)

    def test_customer_can_cancel_while_shipping(self):
        for new_status in ["confirmed", "preparing", "shipped"]:
            self.set_status(new_status)
        response = self.customer_client.post(f"/api/orders/{self.order.code}/cancel/", {}, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)
        self.order.refresh_from_db()
        self.assertEqual(self.order.status, Order.Status.CANCELLED)

    def test_delivered_order_cannot_be_cancelled(self):
        for new_status in ["confirmed", "preparing", "shipped", "delivered"]:
            self.set_status(new_status)
        response = self.customer_client.post(f"/api/orders/{self.order.code}/cancel/", {}, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.order.refresh_from_db()
        self.assertEqual(self.order.status, Order.Status.DELIVERED)

    def test_history_records_who_changed_it(self):
        self.set_status("confirmed", note="متوفر")
        last = self.order.history.last()
        self.assertEqual(last.changed_by, self.seller)
        self.assertEqual(last.note, "متوفر")
        self.assertEqual(last.from_status, Order.Status.NEW)


class SellerSummaryTests(OrderTestCase):
    def summary(self):
        response = self.seller_client.get("/api/seller/summary/")
        self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)
        return response.data

    def test_numbers_come_from_real_orders(self):
        response = self.place([{"product_id": self.shoes.id, "quantity": 1}])
        code = response.data["orders"][0]["code"]
        self.seller_client.post(
            f"/api/seller/orders/{code}/status/", {"status": "confirmed"}, format="json"
        )

        data = self.summary()
        self.assertEqual(data["orders"]["total"], 1)
        self.assertEqual(data["orders"]["new"], 0)
        self.assertEqual(data["orders"]["in_progress"], 1)
        self.assertEqual(Decimal(data["money"]["pending_total"]), Decimal("1959.00"))
        self.assertEqual(Decimal(data["money"]["sales_total"]), Decimal("0.00"))
        self.assertEqual(data["recent_orders"][0]["code"], code)
        self.assertEqual(data["recent_orders"][0]["customer_name"], "آلاء محمد")
        self.assertEqual(data["money"]["pending_total"], "1959.00")  # نص بمنزلتين
        self.assertEqual(data["products"]["total"], 2)

    def test_sales_count_only_delivered_orders(self):
        response = self.place([{"product_id": self.shoes.id, "quantity": 1}])
        code = response.data["orders"][0]["code"]
        for new_status in ["confirmed", "preparing", "shipped", "delivered"]:
            self.seller_client.post(
                f"/api/seller/orders/{code}/status/", {"status": new_status}, format="json"
            )
        data = self.summary()
        self.assertEqual(Decimal(data["money"]["sales_total"]), Decimal("1959.00"))
        self.assertEqual(Decimal(data["money"]["month_sales_total"]), Decimal("1959.00"))
        self.assertEqual(Decimal(data["money"]["pending_total"]), Decimal("0.00"))
        self.assertEqual(data["orders"]["delivered"], 1)

    def test_cancelled_order_not_counted_in_money(self):
        response = self.place([{"product_id": self.shoes.id, "quantity": 1}])
        code = response.data["orders"][0]["code"]
        self.customer_client.post(f"/api/orders/{code}/cancel/", {}, format="json")
        data = self.summary()
        self.assertEqual(data["orders"]["cancelled"], 1)
        self.assertEqual(Decimal(data["money"]["pending_total"]), Decimal("0.00"))
        self.assertEqual(data["recent_orders"], [])

    def test_low_stock_and_out_of_stock(self):
        self.headphones.stock = 2
        self.headphones.save(update_fields=["stock"])
        self.shoes.stock = 0
        self.shoes.save(update_fields=["stock"])
        data = self.summary()
        self.assertEqual(data["products"]["out_of_stock"], 1)
        names = [item["name"] for item in data["products"]["low_stock"]]
        self.assertIn("سماعات بلوتوث", names)

    def test_by_status_has_all_states(self):
        data = self.summary()
        values = [item["value"] for item in data["orders"]["by_status"]]
        self.assertEqual(values, ["new", "confirmed", "preparing", "shipped", "delivered", "cancelled"])

    def test_customer_cannot_read_summary(self):
        response = self.customer_client.get("/api/seller/summary/")
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)


class DuplicateOrderTests(OrderTestCase):
    def test_same_idempotency_key_returns_same_order(self):
        first = self.place([{"product_id": self.shoes.id, "quantity": 1}], key="checkout-1")
        second = self.place([{"product_id": self.shoes.id, "quantity": 1}], key="checkout-1")
        self.assertEqual(first.status_code, status.HTTP_201_CREATED)
        self.assertEqual(second.status_code, status.HTTP_200_OK)
        self.assertFalse(first.data["reused"])
        self.assertTrue(second.data["reused"])
        self.assertEqual(first.data["orders"][0]["code"], second.data["orders"][0]["code"])
        self.assertEqual(Order.objects.count(), 1)
        self.shoes.refresh_from_db()
        self.assertEqual(self.shoes.stock, 9)  # اتخصم مرة واحدة بس

    def test_double_tap_without_key_is_reused(self):
        first = self.place([{"product_id": self.shoes.id, "quantity": 1}])
        second = self.place([{"product_id": self.shoes.id, "quantity": 1}])
        self.assertEqual(first.status_code, status.HTTP_201_CREATED)
        self.assertEqual(second.status_code, status.HTTP_200_OK)
        self.assertTrue(second.data["reused"])
        self.assertEqual(Order.objects.count(), 1)

    def test_different_address_is_a_real_second_order(self):
        self.place([{"product_id": self.shoes.id, "quantity": 1}])
        self.place(
            [{"product_id": self.shoes.id, "quantity": 1}],
            address="شارع تاني خالص، جنب المستشفى",
        )
        self.assertEqual(Order.objects.count(), 2)

    def test_different_items_are_not_duplicates(self):
        self.place([{"product_id": self.shoes.id, "quantity": 1}])
        self.place([{"product_id": self.headphones.id, "quantity": 1}])
        self.assertEqual(Order.objects.count(), 2)

    @override_settings(DUPLICATE_ORDER_WINDOW_SECONDS=0)
    def test_window_can_be_disabled(self):
        self.place([{"product_id": self.shoes.id, "quantity": 1}])
        second = self.place([{"product_id": self.shoes.id, "quantity": 1}])
        self.assertEqual(second.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Order.objects.count(), 2)

    def test_multi_store_replay_returns_both_orders(self):
        other_seller = make_user("seller3@example.com", role=User.Role.SELLER)
        other_store = make_store(other_seller, name="جلود النيل")
        bag = make_product(other_store, name="حقيبة جلد", price="1150.00", shipping="50.00", stock=4)
        items = [{"product_id": self.shoes.id, "quantity": 1}, {"product_id": bag.id, "quantity": 1}]

        first = self.place(items, key="cart-9")
        second = self.place(items, key="cart-9")
        self.assertEqual(len(first.data["orders"]), 2)
        self.assertEqual(len(second.data["orders"]), 2)
        self.assertEqual(Order.objects.count(), 2)
        self.assertEqual(
            sorted(order["code"] for order in first.data["orders"]),
            sorted(order["code"] for order in second.data["orders"]),
        )

    def test_key_accepted_in_body(self):
        payload = {
            "items": [{"product_id": self.shoes.id, "quantity": 1}],
            **self.shipping_payload(),
            "idempotency_key": "body-key-1",
        }
        first = self.customer_client.post("/api/orders/place/", payload, format="json")
        second = self.customer_client.post("/api/orders/place/", payload, format="json")
        self.assertEqual(first.status_code, status.HTTP_201_CREATED)
        self.assertEqual(second.status_code, status.HTTP_200_OK)
        self.assertEqual(Order.objects.count(), 1)

    def test_replay_does_not_reduce_stock_again(self):
        self.place([{"product_id": self.shoes.id, "quantity": 2}], key="stock-key")
        self.place([{"product_id": self.shoes.id, "quantity": 2}], key="stock-key")
        self.shoes.refresh_from_db()
        self.assertEqual(self.shoes.stock, 8)
