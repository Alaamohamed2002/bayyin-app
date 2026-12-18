from rest_framework import serializers

from apps.common.validators import normalize_phone
from .models import Store


class StorePublicSerializer(serializers.ModelSerializer):
    seller_type_label = serializers.CharField(source="get_seller_type_display", read_only=True)
    city_label = serializers.CharField(source="get_city_display", read_only=True)
    products_count = serializers.SerializerMethodField()
    logo_url = serializers.SerializerMethodField()
    owner_name = serializers.CharField(source="owner.full_name", read_only=True)
    categories = serializers.SerializerMethodField()
    min_final_price = serializers.SerializerMethodField()
    max_final_price = serializers.SerializerMethodField()

    class Meta:
        model = Store
        fields = [
            "id", "name", "slug", "seller_type", "seller_type_label",
            "city", "city_label", "description", "phone", "logo_url", "owner_name",
            "rating_average", "rating_count", "products_count", "categories",
            "min_final_price", "max_final_price", "created_at",
        ]

    def get_logo_url(self, obj):
        if not obj.logo:
            return None
        request = self.context.get("request")
        return request.build_absolute_uri(obj.logo.url) if request else obj.logo.url

    def get_products_count(self, obj):
        prefetched = getattr(obj, "active_products", None)
        if prefetched is not None:
            return len(prefetched)
        annotated = getattr(obj, "products_count_active", None)
        return annotated if annotated is not None else obj.products.filter(is_active=True).count()

    def _annotated(self, obj, name):
        return getattr(obj, name, None)

    def get_min_final_price(self, obj):
        value = self._annotated(obj, "min_final_price")
        return str(value) if value is not None else None

    def get_max_final_price(self, obj):
        value = self._annotated(obj, "max_final_price")
        return str(value) if value is not None else None

    def get_categories(self, obj):
        products = getattr(obj, "active_products", None)
        if products is None:
            products = obj.products.filter(is_active=True).select_related("category")
        seen = {}
        for product in products:
            seen[product.category.slug] = {
                "id": product.category_id,
                "name": product.category.name,
                "slug": product.category.slug,
            }
        return list(seen.values())


class StoreWriteSerializer(serializers.ModelSerializer):
    class Meta:
        model = Store
        fields = ["name", "seller_type", "city", "description", "phone", "logo", "is_active"]

    def validate_name(self, value):
        name = value.strip()
        if len(name) < 3:
            raise serializers.ValidationError("اسم المتجر قصير أوي.")
        qs = Store.objects.filter(name__iexact=name)
        if self.instance:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise serializers.ValidationError("في متجر تاني بنفس الاسم. جرّبي اسم مختلف.")
        return name

    def validate_phone(self, value):
        return normalize_phone(value) if value else ""
