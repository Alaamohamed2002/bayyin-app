"""صلاحيات الوصول: البائع بيشوف متجره وطلباته بس، والعميل بيشوف طلباته بس."""
from rest_framework.permissions import SAFE_METHODS, BasePermission


def is_seller(user) -> bool:
    return bool(user and user.is_authenticated and user.role == user.Role.SELLER)


def seller_store(user):
    """المتجر الخاص بالبائع، أو None لو لسه معملوش متجر."""
    if not is_seller(user):
        return None
    return getattr(user, "store", None)


class IsSeller(BasePermission):
    message = "الجزء ده للبائعين بس."

    def has_permission(self, request, view):
        return is_seller(request.user)


class IsSellerWithStore(BasePermission):
    message = "اعملي متجر الأول قبل ما تضيفي منتجات."

    def has_permission(self, request, view):
        return is_seller(request.user) and seller_store(request.user) is not None


class IsProductOwner(BasePermission):
    message = "المنتج ده مش بتاعك."

    def has_object_permission(self, request, view, obj):
        if request.method in SAFE_METHODS:
            return True
        store = seller_store(request.user)
        return store is not None and obj.store_id == store.id


class IsStoreOwner(BasePermission):
    message = "المتجر ده مش بتاعك."

    def has_object_permission(self, request, view, obj):
        if request.method in SAFE_METHODS:
            return True
        store = seller_store(request.user)
        return store is not None and obj.id == store.id


class IsOrderParticipant(BasePermission):
    """العميل صاحب الطلب أو صاحب المتجر."""

    message = "الطلب ده مش بتاعك."

    def has_object_permission(self, request, view, obj):
        if obj.customer_id == request.user.id:
            return True
        store = seller_store(request.user)
        return store is not None and obj.store_id == store.id
