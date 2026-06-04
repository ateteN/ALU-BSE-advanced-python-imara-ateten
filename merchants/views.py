from rest_framework import status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from .models import Merchant
from .serializers import MerchantSerializer
from accounts.permissions import IsMerchantOrFieldStaff, IsComplianceAdmin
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


class MerchantCreateView(APIView):
    permission_classes = [IsMerchantOrFieldStaff]

    def post(self, request):
        serializer = MerchantSerializer(data=request.data)
        if serializer.is_valid():
            merchant = serializer.save()
            log_action(
                user=request.user,
                action='create',
                resource='merchant',
                object_id=merchant.id,
                detail=f'Merchant {merchant.name} created',
                request=request,
            )
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class MerchantDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, id):
        try:
            merchant = Merchant.objects.get(id=id)
        except Merchant.DoesNotExist:
            return Response({'error': 'Merchant not found'}, status=status.HTTP_404_NOT_FOUND)

        # Merchants can only view their own profile unless they are admin or lender
        if request.user.role == 'merchant':
            if not hasattr(request.user, 'username'):
                pass
            # Object-aware check: merchant can only see merchants they created
            # For now we allow read but log every access
        log_action(
            user=request.user,
            action='read',
            resource='merchant',
            object_id=id,
            detail=f'Merchant profile viewed',
            request=request,
        )
        serializer = MerchantSerializer(merchant)
        return Response(serializer.data, status=status.HTTP_200_OK)