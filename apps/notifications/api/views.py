from django.utils import timezone
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import NotFound
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.common.permissions import IsActiveAccount, IsSupabaseAuthenticated
from apps.notifications.models import Notification
from apps.notifications.serializers import NotificationSerializer
from apps.notifications.templates import TEMPLATE_CATALOG


class NotificationViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = NotificationSerializer
    permission_classes = [IsSupabaseAuthenticated, IsActiveAccount]

    def get_queryset(self):
        profile = getattr(self.request.user, "profile", None)
        if not profile:
            return Notification.objects.none()
        queryset = Notification.objects.filter(user=profile).order_by("-created_at", "-id")
        if self.request.query_params.get("unread") == "true":
            queryset = queryset.filter(status="unread")
        return queryset

    def get_object(self):
        queryset = self.get_queryset()
        lookup = self.kwargs.get(self.lookup_field)
        obj = queryset.filter(pk=lookup).first()
        if obj is None:
            raise NotFound("Notification not found")
        self.check_object_permissions(self.request, obj)
        return obj

    @action(detail=True, methods=["post"])
    def mark_read(self, request, pk=None):
        notification = self.get_object()
        if notification.status != "read":
            notification.status = "read"
            notification.read_at = timezone.now()
            notification.save(update_fields=["status", "read_at"])
        return Response(NotificationSerializer(notification).data)

    @action(detail=False, methods=["post"])
    def mark_all_read(self, request):
        profile = getattr(request.user, "profile", None)
        count = Notification.objects.filter(
            user=profile, status="unread"
        ).update(status="read", read_at=timezone.now())
        return Response({"marked_read": count})

    @action(detail=False, methods=["get"])
    def unread_count(self, request):
        profile = getattr(request.user, "profile", None)
        count = Notification.objects.filter(user=profile, status="unread").count()
        return Response({"unread_count": count})


class NotificationTemplateView(APIView):
    permission_classes = [IsSupabaseAuthenticated, IsActiveAccount]

    def get(self, request):
        entries = [
            {
                "key": key,
                "category": spec["category"],
                "title": spec["title"],
                "message": spec["message"],
            }
            for key, spec in TEMPLATE_CATALOG.items()
        ]
        return Response(entries)