from rest_framework import serializers
from .models import FinancingRequest


class FinancingRequestSerializer(serializers.ModelSerializer):
    class Meta:
        model = FinancingRequest
        fields = ['id', 'merchant', 'amount', 'currency', 'term_days', 'purpose', 'status', 'created_at', 'updated_at']
        read_only_fields = ['id', 'status', 'created_at', 'updated_at']