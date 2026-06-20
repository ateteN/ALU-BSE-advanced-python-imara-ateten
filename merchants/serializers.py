from rest_framework import serializers
from .models import Merchant


class MerchantSerializer(serializers.ModelSerializer):
    class Meta:
        model = Merchant
        fields = ['id', 'name', 'registration_number', 'contact_email', 'created_at', 'updated_at']
        read_only_fields = ['id', 'created_at', 'updated_at']


class MerchantPublicSerializer(serializers.ModelSerializer):
    class Meta:
        model = Merchant
        fields = ['id', 'name', 'created_at']
        read_only_fields = fields
