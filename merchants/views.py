from rest_framework import status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import AllowAny, IsAuthenticated
from .models import Merchant
from .serializers import MerchantSerializer, MerchantPublicSerializer
from accounts.models import AuditLog


def log_action(user, action, resource, object_id=None, detail='', request=None):
    ip = None
    if request:
        x_forwarded = request.META.get('HTTP_X_FORWARDED_FOR')
        ip = x_forwarded.split(',')[0] if x_forwarded else request.META.get('REMOTE_ADDR')

    is_anonymous = not user or not user.is_authenticated

    AuditLog.objects.create(
        user=None if is_anonymous else user,
        action=action,
        resource=resource,
        object_id=str(object_id) if object_id else None,
        detail=f'[anonymous caller] {detail}' if is_anonymous else detail,
        ip_address=ip,
    )

class MerchantCreateView(APIView):
    permission_classes = [AllowAny]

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
    permission_classes = [AllowAny]

    PRIVILEGED_ROLES = ('lender_partner', 'compliance_admin')

    def _can_see_full_record(self, request, merchant):
        user = request.user
        if not user.is_authenticated:
            return False
        if user.is_staff or user.role in self.PRIVILEGED_ROLES:
            return True
        return user.role == 'merchant' and user.email and user.email == merchant.contact_email

    def get(self, request, id):
        try:
            merchant = Merchant.objects.get(id=id)
        except Merchant.DoesNotExist:
            return Response({'error': 'Merchant not found'}, status=status.HTTP_404_NOT_FOUND)

        log_action(
            user=request.user,
            action='read',
            resource='merchant',
            object_id=id,
            detail='Merchant profile viewed',
            request=request,
        )

        if self._can_see_full_record(request, merchant):
            serializer = MerchantSerializer(merchant)
        else:
            serializer = MerchantPublicSerializer(merchant)
        return Response(serializer.data, status=status.HTTP_200_OK)
