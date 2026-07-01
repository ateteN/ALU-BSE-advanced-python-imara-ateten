from rest_framework import serializers
from .models import User, AuditLog

# apply read only role field to prevent users from setting their own role during registration
# and removing role if present in validated_data, ensuring that merchaint is the default role for new users
class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=8)

    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'password', 'role']
        read_only_fields = ['id', 'role']

    def create(self, validated_data):
        password = validated_data.pop('password')
        validated_data.pop('role', None)
        user = User(**validated_data, role='merchant')
        user.set_password(password)
        user.save()
        return user


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'role']


class AuditLogSerializer(serializers.ModelSerializer):
    user = UserSerializer(read_only=True)

    class Meta:
        model = AuditLog
        fields = ['id', 'user', 'action', 'resource', 'object_id', 'detail', 'ip_address', 'timestamp']