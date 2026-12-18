"""يملا نص البحث للمنتجات الموجودة قبل ما نضيف البحث المطبَّع."""
import re

from django.db import migrations

DIACRITICS = re.compile(r"[\u0610-\u061A\u064B-\u065F\u0670\u06D6-\u06ED\u0640]")
PUNCT = re.compile(r"[\u060C\u061B\u061F\u066A-\u066D\u06D4]")
SPACES = re.compile(r"\s+")
_ALEF = re.compile(r"[\u0622\u0623\u0625\u0671]")
_LONG_VOWELS = re.compile(r"[\u0627\u0648\u064A]")


def normalize(text):
    value = str(text or "")
    value = value.translate(str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789"))
    value = DIACRITICS.sub("", value)
    value = _ALEF.sub("\u0627", value)
    value = value.replace("\u0629", "\u0647").replace("\u0649", "\u064A")
    value = value.replace("\u0624", "\u0648").replace("\u0626", "\u064A")
    value = PUNCT.sub(" ", value)
    value = value.lower()
    return SPACES.sub(" ", value).strip()


def skeleton(text):
    words = []
    for word in normalize(text).split(" "):
        stripped = _LONG_VOWELS.sub("", word)
        words.append(stripped if len(stripped) >= 3 else word)
    return " ".join(words)


def forwards(apps, schema_editor):
    Product = apps.get_model("catalog", "Product")
    for product in Product.objects.select_related("store", "category").iterator():
        text = normalize(" ".join(filter(None, [
            product.name, product.description,
            product.store.name if product.store_id else "",
            product.category.name if product.category_id else "",
        ])))
        Product.objects.filter(pk=product.pk).update(search_text=text, search_skeleton=skeleton(text))


def backwards(apps, schema_editor):
    apps.get_model("catalog", "Product").objects.update(search_text="", search_skeleton="")


class Migration(migrations.Migration):
    dependencies = [("catalog", "0004_product_search_skeleton_product_search_text")]
    operations = [migrations.RunPython(forwards, backwards)]
