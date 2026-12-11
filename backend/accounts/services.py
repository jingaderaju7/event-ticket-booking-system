from django.contrib.auth import authenticate, get_user_model
from django.db import transaction
from rest_framework.exceptions import AuthenticationFailed
from rest_framework_simplejwt.tokens import RefreshToken


class AuthService:
    """Application service handling user registration, authentication, and JWT issuance."""

    def __init__(self, user_model=None):
        self._user_model = user_model or get_user_model()

    @staticmethod
    def resolve_role(user):
        """Return 'admin' for staff/superusers or role='admin', otherwise 'user'."""
        if (
            bool(user.is_staff)
            or bool(user.is_superuser)
            or getattr(user, "role", None) == "admin"
        ):
            return "admin"
        return "user"

    def build_user_payload(self, user):
        """Return public user representation including resolved role."""
        return {
            "id": user.id,
            "username": user.username,
            "email": user.email,
            "role": self.resolve_role(user),
        }

    @transaction.atomic
    def register_user(self, username, email, password):
        """Create a regular non-admin user account."""
        return self._user_model.objects.create_user(
            username=username,
            email=email,
            password=password,
        )

    def authenticate_user(self, username, password):
        """Verify credentials and return the authenticated user or raise 401."""
        user = authenticate(username=username, password=password)
        if user is None or not user.is_active:
            raise AuthenticationFailed("Invalid username or password.")
        return user

    def login_user(self, username, password):
        """Authenticate credentials and return JWT token pair with user payload."""
        user = self.authenticate_user(username=username, password=password)
        refresh = RefreshToken.for_user(user)
        return {
            "access": str(refresh.access_token),
            "refresh": str(refresh),
            "user": self.build_user_payload(user),
        }
