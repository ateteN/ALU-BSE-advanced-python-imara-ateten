from rest_framework import status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.pagination import PageNumberPagination
from .models import FinancingRequest
from .serializers import FinancingRequestSerializer
from .tasks import send_financing_alert
from accounts.permissions import IsMerchantOrFieldStaff, IsLenderOrComplianceAdmin
from accounts.models import AuditLog


def log_action(user, action, resource, object_id=None, detail='', request=None):
    ip = None
    if request:
        x_forwarded = request.META.get('HTTP_X_FORWARDED_FOR')
        ip = x_forwarded.split(',')[0] if x_forwarded else request.META.get('REMOTE_ADDR')
    AuditLog.objects.create(
        user=user,
        action=action,
        resource=resource,
        object_id=str(object_id) if object_id else None,
        detail=detail,
        ip_address=ip,
    )


class FinancingRequestView(APIView):

    def get_permissions(self):
        if self.request.method == 'POST':
            return [IsMerchantOrFieldStaff()]
        return [IsLenderOrComplianceAdmin()]

    def post(self, request):
        serializer = FinancingRequestSerializer(data=request.data)
        if serializer.is_valid():
            instance = serializer.save()
            log_action(
                user=request.user,
                action='create',
                resource='financing_request',
                object_id=instance.id,
                detail=f'Financing request created for merchant {instance.merchant_id}',
                request=request,
            )
            try:
                send_financing_alert.delay(instance.id, 'created')
            except Exception:
                pass
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def get(self, request):
        # Merchants only see their own requests
        if request.user.role == 'merchant':
            queryset = FinancingRequest.objects.filter(
                merchant__contact_email=request.user.email
            ).order_by('-created_at')
        else:
            queryset = FinancingRequest.objects.all().order_by('-created_at')

        log_action(
            user=request.user,
            action='read',
            resource='financing_request',
            detail=f'Financing request list accessed by {request.user.username} ({request.user.role})',
            request=request,
        )

        paginator = PageNumberPagination()
        paginator.page_size = 20
        page = paginator.paginate_queryset(queryset, request)
        serializer = FinancingRequestSerializer(page, many=True)
        return paginator.get_paginated_response(serializer.data)