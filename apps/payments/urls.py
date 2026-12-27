from django.urls import include, path
from rest_framework import routers

from apps.payments.api.views import CashSettlementView, PaymentMethodViewSet, PaymentViewSet, RefundRequestView

router = routers.DefaultRouter()
router.register(r"", PaymentViewSet, basename="payment")
router.register(r"payment-methods", PaymentMethodViewSet, basename="payment-method")

urlpatterns = [
    path("cash/", CashSettlementView.as_view(), name="cash-settlement"),
    path("refunds/", RefundRequestView.as_view(), name="refund-request"),
    path("", include(router.urls)),
]