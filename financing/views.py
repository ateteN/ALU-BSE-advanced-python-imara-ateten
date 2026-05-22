from rest_framework import status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.pagination import PageNumberPagination
from .models import FinancingRequest
from .serializers import FinancingRequestSerializer
from .tasks import send_financing_alert


class FinancingRequestView(APIView):
    def post(self, request):
        serializer = FinancingRequestSerializer(data=request.data)
        if serializer.is_valid():
            instance = serializer.save()
            try:
                send_financing_alert.delay(instance.id, 'created')
            except Exception:
                pass
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def get(self, request):
        queryset = FinancingRequest.objects.all().order_by('-created_at')
        paginator = PageNumberPagination()
        paginator.page_size = 20
        page = paginator.paginate_queryset(queryset, request)
        serializer = FinancingRequestSerializer(page, many=True)
        return paginator.get_paginated_response(serializer.data)