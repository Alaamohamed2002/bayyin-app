from django.urls import path

from .views import (
    CancelOrderView,
    MyOrderListView,
    OrderDetailView,
    PlaceOrderView,
    SellerOrderListView,
    SellerOrderStatusView,
    SellerSummaryView,
)

urlpatterns = [
    path("orders/", MyOrderListView.as_view(), name="order-list"),
    path("orders/place/", PlaceOrderView.as_view(), name="order-place"),
    path("orders/<str:code>/", OrderDetailView.as_view(), name="order-detail"),
    path("orders/<str:code>/cancel/", CancelOrderView.as_view(), name="order-cancel"),
    path("seller/orders/", SellerOrderListView.as_view(), name="seller-order-list"),
    path("seller/orders/<str:code>/status/", SellerOrderStatusView.as_view(), name="seller-order-status"),
    path("seller/summary/", SellerSummaryView.as_view(), name="seller-summary"),
]
