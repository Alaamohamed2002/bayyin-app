from django.urls import path

from .views import (
    CategoryListView,
    MyProductDetailView,
    MyProductListView,
    ProductDetailView,
    ProductImageUploadView,
    ProductListView,
)

urlpatterns = [
    path("categories/", CategoryListView.as_view(), name="category-list"),
    path("products/", ProductListView.as_view(), name="product-list"),
    path("products/<int:pk>/", ProductDetailView.as_view(), name="product-detail"),
    path("seller/products/", MyProductListView.as_view(), name="seller-product-list"),
    path("seller/products/<int:pk>/", MyProductDetailView.as_view(), name="seller-product-detail"),
    path("seller/products/<int:pk>/images/", ProductImageUploadView.as_view(), name="seller-product-image-upload"),
    path("seller/products/<int:pk>/images/<int:image_id>/", ProductImageUploadView.as_view(), name="seller-product-image-detail"),
]
