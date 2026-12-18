"""يحوّل صور المنتجات القديمة لـ WebP ويعملها مصغّرة."""
from django.core.management.base import BaseCommand
from django.db.models import Q

from apps.catalog.images import process_upload
from apps.catalog.models import ProductImage


class Command(BaseCommand):
    help = "يعالج صور المنتجات اللي اتuploadت قبل ما نضيف التحويل لـ WebP."

    def add_arguments(self, parser):
        parser.add_argument("--all", action="store_true", help="يعيد معالجة كل الصور حتى لو ليها مصغّرة.")

    def handle(self, *args, **options):
        queryset = ProductImage.objects.all()
        if not options["all"]:
            queryset = queryset.filter(Q(thumb="") | Q(thumb__isnull=True))
        done = 0
        for image in queryset.iterator():
            if not image.image:
                continue
            try:
                image.image.open("rb")
                main, thumb, width, height = process_upload(image.image)
                stem = image.image.name.rsplit("/", 1)[-1].rsplit(".", 1)[0][:70]
                image.image.save(f"{stem}.webp", main, save=False)
                image.thumb.save(f"{stem}-thumb.webp", thumb, save=False)
                image.width = width
                image.height = height
                image.save(update_fields=["image", "thumb", "width", "height"])
                done += 1
                self.stdout.write(f"✔ {image.id} — {image.product.name}")
            except Exception as exc:  # noqa: BLE001 - نكمّل باقي الصور
                self.stderr.write(f"✘ {image.id}: {exc}")
        self.stdout.write(self.style.SUCCESS(f"اتعالجت {done} صورة."))
