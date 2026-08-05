from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from .models import TrainingSession
from .serializers import TrainingSerializer

class TrainingListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        sessions = TrainingSession.objects.all()
        serializer = TrainingSerializer(sessions, many=True)
        return Response(serializer.data)

    def post(self, request):
        serializer = TrainingSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=201)
        return Response(serializer.errors, status=400)