from django.urls import path
from .views import FinancingRequestView

urlpatterns = [
    path('requests/', FinancingRequestView.as_view(), name='financing-requests'),
]