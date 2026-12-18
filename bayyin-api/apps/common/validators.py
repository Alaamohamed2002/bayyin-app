"""تحقق مشترك من الأرقام والملفات."""
import re

from django.core.exceptions import ValidationError

PHONE_RE = re.compile(r"^\+?\d{8,15}$")


def normalize_phone(value: str) -> str:
    """يشيل المسافات والشرطات ويوحّد الصيغة المصرية +20."""
    if not value:
        return ""
    cleaned = re.sub(r"[\s\-()]", "", str(value))
    if cleaned.startswith("00"):
        cleaned = "+" + cleaned[2:]
    if cleaned.startswith("0") and len(cleaned) == 11:
        cleaned = "+20" + cleaned[1:]
    return cleaned


def validate_phone(value: str) -> str:
    cleaned = normalize_phone(value)
    if not cleaned or not PHONE_RE.match(cleaned):
        raise ValidationError("رقم الموبايل مش صح. اكتبه زي 01012345678 أو +201012345678.")
    return cleaned


MAX_IMAGE_BYTES = 5 * 1024 * 1024
ALLOWED_IMAGE_TYPES = {"image/jpeg", "image/png", "image/webp"}


def validate_product_image(file_obj):
    if file_obj.size > MAX_IMAGE_BYTES:
        raise ValidationError("الصورة أكبر من 5 ميجا. صغّريها وارفعيها تاني.")
    content_type = getattr(file_obj, "content_type", "")
    if content_type and content_type not in ALLOWED_IMAGE_TYPES:
        raise ValidationError("مسموح بصور JPG أو PNG أو WebP بس.")
