"""حسابات المستخدمين: عميل أو بائع. الدخول بالإيميل، والباسورد متخزن مشفّر."""
from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin
from django.core.validators import EmailValidator
from django.db import models
from django.utils import timezone

from apps.common.validators import normalize_phone


class UserManager(BaseUserManager):
    use_in_migrations = True

    def _create(self, email, password, **extra_fields):
        if not email:
            raise ValueError("الإيميل مطلوب.")
        email = self.normalize_email(email).strip().lower()
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_user(self, email, password=None, **extra_fields):
        extra_fields.setdefault("role", User.Role.CUSTOMER)
        extra_fields.setdefault("is_staff", False)
        extra_fields.setdefault("is_superuser", False)
        return self._create(email, password, **extra_fields)

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault("role", User.Role.SELLER)
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        if extra_fields.get("is_staff") is not True:
            raise ValueError("الأدمن لازم يكون is_staff=True.")
        return self._create(email, password, **extra_fields)


class User(AbstractBaseUser, PermissionsMixin):
    class Role(models.TextChoices):
        CUSTOMER = "customer", "عميل"
        SELLER = "seller", "بائع"

    email = models.EmailField("الإيميل", unique=True, validators=[EmailValidator()])
    full_name = models.CharField("الاسم", max_length=120)
    phone = models.CharField("الموبايل", max_length=20, blank=True)
    role = models.CharField("النوع", max_length=10, choices=Role.choices, default=Role.CUSTOMER)
    is_active = models.BooleanField("نشط", default=True)
    is_staff = models.BooleanField("فريق الإدارة", default=False)
    date_joined = models.DateTimeField("تاريخ التسجيل", default=timezone.now)

    objects = UserManager()

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["full_name"]

    class Meta:
        verbose_name = "مستخدم"
        verbose_name_plural = "المستخدمين"
        ordering = ["-date_joined"]

    def __str__(self):
        return f"{self.full_name} <{self.email}>"

    def save(self, *args, **kwargs):
        if self.email:
            self.email = self.email.strip().lower()
        if self.phone:
            self.phone = normalize_phone(self.phone)
        super().save(*args, **kwargs)

    @property
    def first_name(self):
        return self.full_name.split(" ")[0] if self.full_name else ""
