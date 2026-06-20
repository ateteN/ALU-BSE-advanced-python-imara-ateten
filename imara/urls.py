from django.contrib import admin
from django.urls import path, include
from django.http import JsonResponse
from django.db import connections
from django.db.utils import OperationalError
import logging

logger = logging.getLogger('imara')


def health_check(request):
    return JsonResponse({'status': 'ok', 'service': 'Imara Financial Services'})


def readiness_check(request):
    checks = {}
    overall_ok = True

    db_conn = connections['default']
    try:
        db_conn.cursor()
        checks['database'] = 'ok'
    except OperationalError as exc:
        checks['database'] = 'unreachable'
        overall_ok = False
        logger.error(f'Readiness check failed: database unreachable: {exc}')

    status_code = 200 if overall_ok else 503
    return JsonResponse(
        {'status': 'ready' if overall_ok else 'not_ready', 'checks': checks},
        status=status_code,
    )


urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/health/', health_check, name='health-check'),
    path('api/ready/', readiness_check, name='readiness-check'),
    path('api/auth/', include('accounts.urls')),
    path('api/merchants/', include('merchants.urls')),
    path('api/financing/', include('financing.urls')),
]
