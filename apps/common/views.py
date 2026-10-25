from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response


@api_view(["GET"])
@permission_classes([AllowAny])
def healthcheck(request):
    return Response({"status": "ok", "service": "swift-salone-api"})


@api_view(["GET"])
@permission_classes([AllowAny])
def auth_status(request):
    return Response({
        "authentication": "Supabase JWT bearer tokens are required for protected routes.",
        "issuer": "Supabase Auth",
        "profile_lookup": "public.users via auth_user_id",
    })
