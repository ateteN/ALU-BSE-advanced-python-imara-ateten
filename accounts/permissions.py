from rest_framework.permissions import BasePermission
from rest_framework.throttling import ScopedRateThrottle

class LoginRateThrottle(ScopedRateThrottle):
    scope = 'login'


class IsMerchant(BasePermission):
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.role == 'merchant'


class IsLenderPartner(BasePermission):
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.role == 'lender_partner'


class IsComplianceAdmin(BasePermission):
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.role == 'compliance_admin'


class IsFieldStaff(BasePermission):
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.role == 'field_staff'


class IsMerchantOrFieldStaff(BasePermission):
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.role in ('merchant', 'field_staff')


class IsLenderOrComplianceAdmin(BasePermission):
    def has_permission(self, request, view):
        if not request.user.is_authenticated:
            return False
        if request.user.is_staff:
            return True
        return request.user.role in ('lender_partner', 'compliance_admin')

class IsComplianceAdminOrReadOnly(BasePermission):
    def has_permission(self, request, view):
        if not request.user.is_authenticated:
            return False
        if request.method in ('GET', 'HEAD', 'OPTIONS'):
            return request.user.role in ('lender_partner', 'compliance_admin')
        return request.user.role == 'compliance_admin'
