"""معالجة صور المنتجات: تصغير، تحويل لـ WebP، وصورة مصغّرة للشبكة.

الفكرة إن الموقع يفتح بسرعة على نت ضعيف: الصورة الكبيرة تبقى WebP بحجم معقول،
والكروت في السوق تستخدم المصغّرة.
"""
from io import BytesIO

from django.core.exceptions import ValidationError
from django.core.files.base import ContentFile
from PIL import Image, ImageOps, UnidentifiedImageError

MAX_SIDE = 1400
THUMB_SIDE = 480
MAIN_QUALITY = 82
THUMB_QUALITY = 78


def _as_rgb(image: Image.Image) -> Image.Image:
    if image.mode in ("RGB", "L"):
        return image.convert("RGB")
    if image.mode == "RGBA":
        # خلفية بيضاء للشفافية بدل ما تطلع سودة
        background = Image.new("RGB", image.size, (255, 255, 255))
        background.paste(image, mask=image.split()[-1])
        return background
    return image.convert("RGB")


def process_upload(uploaded_file):
    """يرجّع (صورة كبيرة WebP, صورة مصغّرة WebP, العرض, الطول)."""
    try:
        uploaded_file.seek(0)
        image = Image.open(uploaded_file)
        image = ImageOps.exif_transpose(image)
    except (UnidentifiedImageError, OSError):
        raise ValidationError("الملف ده مش صورة صالحة.")

    image = _as_rgb(image)

    main = image.copy()
    main.thumbnail((MAX_SIDE, MAX_SIDE), Image.LANCZOS)
    main_buffer = BytesIO()
    main.save(main_buffer, format="WEBP", quality=MAIN_QUALITY, method=6)

    thumb = image.copy()
    thumb.thumbnail((THUMB_SIDE, THUMB_SIDE), Image.LANCZOS)
    thumb_buffer = BytesIO()
    thumb.save(thumb_buffer, format="WEBP", quality=THUMB_QUALITY, method=6)

    return (
        ContentFile(main_buffer.getvalue()),
        ContentFile(thumb_buffer.getvalue()),
        main.width,
        main.height,
    )
