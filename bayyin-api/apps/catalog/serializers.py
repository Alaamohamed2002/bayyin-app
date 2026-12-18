from decimal import Decimal

from rest_framework import serializers

from apps.stores.models import Store
from .models import Category, Product, ProductColor, ProductImage


class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ["id", "name", "slug", "position"]


class ProductImageSerializer(serializers.ModelSerializer):
    image = serializers.ImageField(write_only=True, required=False)
    url = serializers.SerializerMethodField()
    thumb_url = serializers.SerializerMethodField()

    class Meta:
        model = ProductImage
        fields = ["id", "image", "url", "thumb_url", "alt_text", "position", "is_primary", "width", "height"]
        read_only_fields = ["id", "url", "thumb_url", "width", "height"]

    def _absolute(self, field):
        if not field:
            return None
        request = self.context.get("request")
        return request.build_absolute_uri(field.url) if request else field.url

    def get_url(self, obj):
        return self._absolute(obj.image)

    def get_thumb_url(self, obj):
        return self._absolute(obj.thumb or obj.image)


class ProductColorSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProductColor
        fields = ["id", "name", "position"]
        read_only_fields = ["id"]


class StoreMiniSerializer(serializers.ModelSerializer):
    city_label = serializers.CharField(source="get_city_display", read_only=True)

    class Meta:
        model = Store
        fields = ["id", "name", "slug", "city", "city_label", "rating_average", "rating_count"]


class ProductPublicSerializer(serializers.ModelSerializer):
    """اللي العميل بيشوفه في السوق."""

    store = StoreMiniSerializer(read_only=True)
    category = CategorySerializer(read_only=True)
    final_price = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)
    in_stock = serializers.BooleanField(read_only=True)
    low_stock = serializers.BooleanField(read_only=True)
    images = ProductImageSerializer(many=True, read_only=True)
    images_count = serializers.SerializerMethodField()
    colors = ProductColorSerializer(many=True, read_only=True)
    primary_image = serializers.SerializerMethodField()

    class Meta:
        model = Product
        fields = [
            "id", "name", "slug", "description", "price", "shipping_price", "final_price",
            "stock", "in_stock", "low_stock", "store", "category", "images", "colors",
            "primary_image", "images_count", "created_at",
        ]

    def get_images_count(self, obj):
        return len(obj.images.all())

    def get_primary_image(self, obj):
        images = list(obj.images.all())
        if not images:
            return None
        image = next((img for img in images if img.is_primary), images[0])
        return ProductImageSerializer(image, context=self.context).data


class ProductWriteSerializer(serializers.ModelSerializer):
    category = serializers.PrimaryKeyRelatedField(queryset=Category.objects.all())
    colors = serializers.ListField(
        child=serializers.CharField(max_length=40), required=False, write_only=True
    )

    class Meta:
        model = Product
        fields = ["id", "name", "category", "description", "price", "shipping_price", "stock", "is_active", "colors"]

    def validate_name(self, value):
        if len(value.strip()) < 3:
            raise serializers.ValidationError("اسم المنتج قصير أوي.")
        return value.strip()

    def validate_price(self, value):
        if value < Decimal("1"):
            raise serializers.ValidationError("السعر لازم يكون 1 جنيه على الأقل.")
        return value

    def validate_shipping_price(self, value):
        if value < 0:
            raise serializers.ValidationError("الشحن مش ممكن يكون بالسالب.")
        return value

    def validate_colors(self, value):
        cleaned = []
        for color in value:
            name = color.strip()
            if name and name not in cleaned:
                cleaned.append(name)
        if len(cleaned) > 10:
            raise serializers.ValidationError("الألوان كتير، خليها 10 بالكتير.")
        return cleaned

    def _sync_colors(self, product, colors):
        if colors is None:
            return
        keep = []
        for position, name in enumerate(colors):
            color, _ = ProductColor.objects.get_or_create(product=product, name=name, defaults={"position": position})
            color.position = position
            color.save(update_fields=["position"])
            keep.append(color.id)
        ProductColor.objects.filter(product=product).exclude(id__in=keep).delete()

    def create(self, validated_data):
        colors = validated_data.pop("colors", None)
        product = Product.objects.create(**validated_data)
        self._sync_colors(product, colors)
        return product

    def update(self, instance, validated_data):
        colors = validated_data.pop("colors", None)
        for field, value in validated_data.items():
            setattr(instance, field, value)
        instance.save()
        self._sync_colors(instance, colors)
        return instance


class SellerProductSerializer(ProductWriteSerializer):
    """نفس حقول الكتابة، وزيادة اللي شاشة البائع محتاجاه للعرض: الصور والقسم النهائي."""

    images = ProductImageSerializer(many=True, read_only=True)
    primary_image = serializers.SerializerMethodField()
    final_price = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)
    in_stock = serializers.BooleanField(read_only=True)
    color_names = serializers.SerializerMethodField()
    category_name = serializers.CharField(source="category.name", read_only=True)

    class Meta(ProductWriteSerializer.Meta):
        fields = ProductWriteSerializer.Meta.fields + [
            "images", "primary_image", "final_price", "in_stock", "color_names", "category_name",
        ]

    def get_primary_image(self, obj):
        images = list(obj.images.all())
        if not images:
            return None
        image = next((img for img in images if img.is_primary), images[0])
        return ProductImageSerializer(image, context=self.context).data

    def get_color_names(self, obj):
        return [color.name for color in obj.colors.all()]
