from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework import status
from rest_framework.test import APIClient

User = get_user_model()


class RegisterTests(TestCase):
    url = "/api/auth/register/"

    def test_register_creates_user_with_hashed_password_and_token(self):
        response = APIClient().post(
            self.url,
            {
                "email": "Nour@Example.com",
                "password": "Str0ngPass!23",
                "full_name": "نور محمد",
                "phone": "01012345678",
                "role": "seller",
            },
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.data)
        self.assertIn("token", response.data)
        user = User.objects.get(email="nour@example.com")
        self.assertNotEqual(user.password, "Str0ngPass!23")
        self.assertTrue(user.check_password("Str0ngPass!23"))
        self.assertEqual(user.role, User.Role.SELLER)
        self.assertEqual(user.phone, "+201012345678")
        self.assertEqual(response.data["user"]["email"], "nour@example.com")
        self.assertNotIn("password", response.data["user"])

    def test_duplicate_email_rejected(self):
        User.objects.create_user(email="dup@example.com", password="Str0ngPass!23", full_name="حد")
        response = APIClient().post(
            self.url,
            {"email": "dup@example.com", "password": "Str0ngPass!23", "full_name": "حد تاني"},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("email", response.data)

    def test_weak_password_rejected(self):
        response = APIClient().post(
            self.url, {"email": "a@example.com", "password": "12345678", "full_name": "اسم تلاتة"}, format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("password", response.data)

    def test_short_name_rejected(self):
        response = APIClient().post(
            self.url, {"email": "b@example.com", "password": "Str0ngPass!23", "full_name": "ب"}, format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("full_name", response.data)

    def test_default_role_is_customer(self):
        response = APIClient().post(
            self.url, {"email": "c@example.com", "password": "Str0ngPass!23", "full_name": "عميل جديد"}, format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["user"]["role"], "customer")


class LoginTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email="lolo@example.com", password="Str0ngPass!23", full_name="آلاء محمد"
        )

    def test_login_returns_token(self):
        response = APIClient().post(
            "/api/auth/login/", {"email": "LOLO@example.com", "password": "Str0ngPass!23"}, format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)
        self.assertIn("token", response.data)

    def test_wrong_password_rejected(self):
        response = APIClient().post(
            "/api/auth/login/", {"email": "lolo@example.com", "password": "wrongpass123"}, format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_inactive_user_cannot_login(self):
        self.user.is_active = False
        self.user.save(update_fields=["is_active"])
        response = APIClient().post(
            "/api/auth/login/", {"email": "lolo@example.com", "password": "Str0ngPass!23"}, format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)


class ProfileTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email="me@example.com", password="Str0ngPass!23", full_name="آلاء محمد"
        )

    def test_me_requires_auth(self):
        response = APIClient().get("/api/auth/me/")
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_token_auth_works(self):
        token = APIClient().post(
            "/api/auth/login/", {"email": "me@example.com", "password": "Str0ngPass!23"}, format="json"
        ).data["token"]
        client = APIClient()
        client.credentials(HTTP_AUTHORIZATION=f"Token {token}")
        response = client.get("/api/auth/me/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["email"], "me@example.com")
        self.assertFalse(response.data["has_store"])

    def test_patch_profile(self):
        client = APIClient()
        client.force_authenticate(user=self.user)
        response = client.patch(
            "/api/auth/me/", {"full_name": "آلاء محمد علي", "phone": "01122334455"}, format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)
        self.user.refresh_from_db()
        self.assertEqual(self.user.full_name, "آلاء محمد علي")
        self.assertEqual(self.user.phone, "+201122334455")

    def test_password_change_revokes_old_token(self):
        client = APIClient()
        client.force_authenticate(user=self.user)
        first = client.post("/api/auth/login/", {}, format="json")
        self.assertEqual(first.status_code, status.HTTP_400_BAD_REQUEST)  # بدون بيانات

        from rest_framework.authtoken.models import Token

        Token.objects.create(user=self.user)
        response = client.post(
            "/api/auth/password/",
            {"old_password": "Str0ngPass!23", "new_password": "An0therPass!45"},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password("An0therPass!45"))
        self.assertEqual(Token.objects.filter(user=self.user).count(), 1)
