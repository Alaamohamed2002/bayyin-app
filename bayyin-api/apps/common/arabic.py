"""تطبيع النص العربي للبحث.

العربي بيتكتب بأشكال مختلفة لنفس الكلمة: أحمد/احمد، قلادة/قلاده، مصطفى/مصطفي،
وكمان التشكيل والتطويل. من غير تطبيع، البحث بيفشل على اختلاف حرف واحد.
"""
import re

# التشكيل والتطويل
DIACRITICS = re.compile(r"[\u0610-\u061A\u064B-\u065F\u0670\u06D6-\u06ED\u0640]")
# علامات ترقيم عربية بتلخبط البحث
PUNCT = re.compile(r"[\u060C\u061B\u061F\u066A-\u066D\u06D4]")
SPACES = re.compile(r"\s+")

_ALEF = re.compile(r"[\u0622\u0623\u0625\u0671]")   # آ أ إ ٱ
_TEH_MARBUTA = re.compile(r"\u0629")                  # ة
_ALEF_MAQSURA = re.compile(r"\u0649")                 # ى
_HAMZA_WAW = re.compile(r"\u0624")                    # ؤ
_HAMZA_YEH = re.compile(r"\u0626")                    # ئ
_ARABIC_INDIC = str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789")
_EXTENDED_INDIC = str.maketrans("۰۱۲۳۴۵۶۷۸۹", "0123456789")

# حروف العلة الطويلة: بتتشال في «الهيكل» عشان الجمع المكسّر يلاقي المفرد
_LONG_VOWELS = re.compile(r"[\u0627\u0648\u064A]")


def normalize_arabic(text: str) -> str:
    """تطبيع كامل: بيوحّد الحروف ويشيل التشكيل ويوحّد المسافات."""
    if not text:
        return ""
    value = str(text)
    value = value.translate(_ARABIC_INDIC).translate(_EXTENDED_INDIC)
    value = DIACRITICS.sub("", value)
    value = _ALEF.sub("\u0627", value)          # كل الألفات → ا
    value = _TEH_MARBUTA.sub("\u0647", value)   # ة → ه
    value = _ALEF_MAQSURA.sub("\u064A", value)  # ى → ي
    value = _HAMZA_WAW.sub("\u0648", value)     # ؤ → و
    value = _HAMZA_YEH.sub("\u064A", value)     # ئ → ي
    value = PUNCT.sub(" ", value)
    value = value.replace("\u0640", "")
    value = value.lower()
    return SPACES.sub(" ", value).strip()


def arabic_skeleton(text: str) -> str:
    """هيكل الكلمة بدون حروف العلة الطويلة: مصابيح ومصباح يبقوا مصبح.

    ده احتياطي بيتستخدم بس لما البحث العادي ميرجّعش حاجة.
    """
    normalized = normalize_arabic(text)
    if not normalized:
        return ""
    words = []
    for word in normalized.split(" "):
        skeleton = _LONG_VOWELS.sub("", word)
        # من غير حروف العلة الكلمة ممكن تبقى قصيرة أوي، فنسيبها زي ما هي
        words.append(skeleton if len(skeleton) >= 3 else word)
    return " ".join(words)


def build_search_text(*parts) -> str:
    """النص اللي بيتخزن للبحث: اسم المنتج + الوصف + المتجر + التصنيف."""
    joined = " ".join(str(part) for part in parts if part)
    return normalize_arabic(joined)


_ARTICLE = re.compile(r"^\u0627\u0644")


def normalize_query(text: str) -> str:
    """تطبيع استعلام البحث: نفس التطبيع، وبعدين شيل «ال» من أول الكلمة.

    عشان «الاحذية» و«احذية» يوصلوا لنفس النتيجة مع البحث الجزئي.
    """
    normalized = normalize_arabic(text)
    words = []
    for word in normalized.split(" "):
        if len(word) > 4 and _ARTICLE.match(word):
            word = word[2:]
        words.append(word)
    return " ".join(words).strip()
