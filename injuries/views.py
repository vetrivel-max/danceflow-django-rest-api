from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from .models import Injury
from .serializers import InjurySerializer

class InjuryListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        injuries = Injury.objects.all()
        serializer = InjurySerializer(injuries, many=True)
        return Response(serializer.data)

    def post(self, request):
        serializer = InjurySerializer(data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=201)
        return Response(serializer.errors, status=400)