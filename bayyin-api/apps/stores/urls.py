from django.urls import path

from .views import MyStoreView, StoreDetailView, StoreListView, StoreLogoView, StoreProductListView

urlpatterns = [
    path("stores/", StoreListView.as_view(), name="store-list"),
    path("stores/<str:slug>/", StoreDetailView.as_view(), name="store-detail"),
    path("stores/<str:slug>/products/", StoreProductListView.as_view(), name="store-products"),
    path("seller/store/", MyStoreView.as_view(), name="seller-store"),
    path("seller/store/logo/", StoreLogoView.as_view(), name="seller-store-logo"),
]
