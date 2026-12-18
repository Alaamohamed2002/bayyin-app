"""التصنيفات الستة اللي كانت في التصميم الأول، بتتزرع في الداتابيز."""
from django.db import migrations

CATEGORIES = [
    ("إلكترونيات", "electronics", 1),
    ("أزياء", "fashion", 2),
    ("المنزل", "home", 3),
    ("الجمال", "beauty", 4),
    ("رياضة", "sports", 5),
]


def seed(apps, schema_editor):
    Category = apps.get_model("catalog", "Category")
    for name, slug, position in CATEGORIES:
        Category.objects.get_or_create(slug=slug, defaults={"name": name, "position": position})


def unseed(apps, schema_editor):
    Category = apps.get_model("catalog", "Category")
    Category.objects.filter(slug__in=[slug for _, slug, _ in CATEGORIES]).delete()


class Migration(migrations.Migration):
    dependencies = [("catalog", "0001_initial")]
    operations = [migrations.RunPython(seed, unseed)]
