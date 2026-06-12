from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView
from .views import RegisterView, LoginView, MeView, AuditLogListView, SessionLoginView

urlpatterns = [
    path('register/', RegisterView.as_view(), name='auth-register'),
    path('token/', LoginView.as_view(), name='auth-token'),
    path('token/refresh/', TokenRefreshView.as_view(), name='auth-token-refresh'),
    path('me/', MeView.as_view(), name='auth-me'),
    path('session-login/', SessionLoginView.as_view(), name='auth-session-login'),
    path('audit-logs/', AuditLogListView.as_view(), name='audit-logs'),
]