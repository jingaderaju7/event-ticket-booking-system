from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.serializers import LoginSerializer, RegisterSerializer
from accounts.services import AuthService


class RegisterView(APIView):
    """Register a new regular user account."""

    permission_classes = [AllowAny]
    authentication_classes = []
    serializer_class = RegisterSerializer
    service_class = AuthService

    def post(self, request):
        serializer = self.serializer_class(data=request.data)
        serializer.is_valid(raise_exception=True)
        service = self.service_class()
        user = service.register_user(
            username=serializer.validated_data["username"],
            email=serializer.validated_data["email"],
            password=serializer.validated_data["password"],
        )
        return Response(service.build_user_payload(user), status=status.HTTP_201_CREATED)


class LoginView(APIView):
    """Authenticate a user and return JWT access/refresh tokens with user metadata."""

    permission_classes = [AllowAny]
    authentication_classes = []
    serializer_class = LoginSerializer
    service_class = AuthService

    def get_authenticate_header(self, request):
        return 'Bearer realm="api"'

    def post(self, request):
        serializer = self.serializer_class(data=request.data)
        serializer.is_valid(raise_exception=True)
        payload = self.service_class().login_user(
            username=serializer.validated_data["username"],
            password=serializer.validated_data["password"],
        )
        return Response(payload, status=status.HTTP_200_OK)
