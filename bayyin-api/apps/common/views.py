"""نقاط مشتركة: قوائم ثابتة بتيجي من السيرفر بدل ما تتكتب في الفرونت."""
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from .choices import GOVERNORATES


class GovernorateListView(APIView):
    """المحافظات اللي الشيك أوت بيعرضها في الاختيار."""

    permission_classes = [AllowAny]

    def get(self, request):
        return Response([{"value": code, "label": label} for code, label in GOVERNORATES])
