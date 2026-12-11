from datetime import timedelta
from decimal import Decimal

import pytest
from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APIClient

from events.models import Event

pytestmark = pytest.mark.django_db

REGISTER_URL = "/api/auth/register"
LOGIN_URL = "/api/auth/login"
EVENTS_URL = "/api/events"


def _assert_field_error(data, field_name, keywords):
    assert data, f"Expected validation error payload for {field_name}."
    if isinstance(data, dict) and field_name in data:
        messages = data[field_name]
        text = " ".join(
            str(m).lower() for m in (messages if isinstance(messages, list) else [messages])
        )
    else:
        text = str(data).lower()
    assert any(kw in text for kw in keywords), (
        f"Expected clear error message for '{field_name}' matching {keywords}, got: {data}"
    )


@pytest.fixture
def api_client():
    return APIClient()


@pytest.fixture
def regular_user():
    User = get_user_model()
    return User.objects.create_user(
        username="existinguser",
        email="existing@example.com",
        password="StrongPassword123!",
    )


@pytest.fixture
def admin_user():
    User = get_user_model()
    return User.objects.create_superuser(
        username="adminuser",
        email="admin@example.com",
        password="AdminPassword123!",
    )


@pytest.fixture
def upcoming_event():
    return Event.objects.create(
        event_code="EVT-JWT-001",
        name="JWT Protected Concert",
        venue="City Arena",
        category="concert",
        date_time=timezone.now() + timedelta(days=5),
        ticket_price=Decimal("65.00"),
        seats_available=100,
    )


class TestRegister:
    def test_register_new_regular_user_returns_201_without_password(self, api_client):
        User = get_user_model()
        payload = {
            "username": "newuser",
            "email": "newuser@example.com",
            "password": "StrongPassword123!",
        }

        response = api_client.post(REGISTER_URL, payload, format="json")

        assert response.status_code == status.HTTP_201_CREATED
        assert "id" in response.data
        assert response.data["username"] == "newuser"
        assert response.data["email"] == "newuser@example.com"
        assert response.data["role"] == "user"
        assert "password" not in response.data
        assert payload["password"] not in str(response.data)

        created_user = User.objects.get(username="newuser")
        assert created_user.email == "newuser@example.com"
        assert created_user.check_password("StrongPassword123!")
        assert not created_user.is_staff
        assert not created_user.is_superuser

    def test_register_duplicate_username_returns_400(self, api_client, regular_user):
        payload = {
            "username": regular_user.username,
            "email": "different@example.com",
            "password": "StrongPassword123!",
        }

        response = api_client.post(REGISTER_URL, payload, format="json")

        assert response.status_code == status.HTTP_400_BAD_REQUEST
        _assert_field_error(response.data, "username", ("exist", "unique", "already", "taken"))

    def test_register_duplicate_email_returns_400(self, api_client, regular_user):
        payload = {
            "username": "anotheruser",
            "email": regular_user.email,
            "password": "StrongPassword123!",
        }

        response = api_client.post(REGISTER_URL, payload, format="json")

        assert response.status_code == status.HTTP_400_BAD_REQUEST
        _assert_field_error(response.data, "email", ("exist", "unique", "already", "in use"))

    @pytest.mark.parametrize(
        "missing_field",
        ["username", "email", "password"],
    )
    def test_register_missing_required_field_returns_400(self, api_client, missing_field):
        payload = {
            "username": "validuser",
            "email": "valid@example.com",
            "password": "StrongPassword123!",
        }
        payload.pop(missing_field)

        response = api_client.post(REGISTER_URL, payload, format="json")

        assert response.status_code == status.HTTP_400_BAD_REQUEST

    @pytest.mark.parametrize(
        "weak_password",
        ["123", "short", "password"],
    )
    def test_register_weak_or_short_password_returns_400(self, api_client, weak_password):
        payload = {
            "username": "weakpassuser",
            "email": "weakpass@example.com",
            "password": weak_password,
        }

        response = api_client.post(REGISTER_URL, payload, format="json")

        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_register_cannot_self_escalate_to_admin(self, api_client):
        User = get_user_model()
        payload = {
            "username": "wannabeadmin",
            "email": "wannabe@example.com",
            "password": "StrongPassword123!",
            "is_staff": True,
            "is_superuser": True,
            "role": "admin",
        }

        response = api_client.post(REGISTER_URL, payload, format="json")

        assert response.status_code == status.HTTP_201_CREATED
        assert response.data["role"] == "user"
        created_user = User.objects.get(username="wannabeadmin")
        assert not created_user.is_staff
        assert not created_user.is_superuser


class TestLogin:
    def test_login_regular_user_returns_tokens_and_user_info(self, api_client, regular_user):
        payload = {
            "username": regular_user.username,
            "password": "StrongPassword123!",
        }

        response = api_client.post(LOGIN_URL, payload, format="json")

        assert response.status_code == status.HTTP_200_OK
        assert isinstance(response.data.get("access"), str) and response.data["access"]
        assert isinstance(response.data.get("refresh"), str) and response.data["refresh"]
        user_info = response.data.get("user")
        assert isinstance(user_info, dict)
        assert user_info["id"] == regular_user.id
        assert user_info["username"] == regular_user.username
        assert user_info["email"] == regular_user.email
        assert user_info["role"] == "user"

    def test_login_admin_user_returns_role_admin(self, api_client, admin_user):
        payload = {
            "username": admin_user.username,
            "password": "AdminPassword123!",
        }

        response = api_client.post(LOGIN_URL, payload, format="json")

        assert response.status_code == status.HTTP_200_OK
        assert isinstance(response.data.get("access"), str) and response.data["access"]
        assert isinstance(response.data.get("refresh"), str) and response.data["refresh"]
        user_info = response.data.get("user")
        assert isinstance(user_info, dict)
        assert user_info["id"] == admin_user.id
        assert user_info["username"] == admin_user.username
        assert user_info["email"] == admin_user.email
        assert user_info["role"] == "admin"

    def test_login_invalid_password_returns_401(self, api_client, regular_user):
        payload = {
            "username": regular_user.username,
            "password": "WrongPassword999!",
        }

        response = api_client.post(LOGIN_URL, payload, format="json")

        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    def test_login_nonexistent_user_returns_401(self, api_client):
        payload = {
            "username": "doesnotexist",
            "password": "SomePassword123!",
        }

        response = api_client.post(LOGIN_URL, payload, format="json")

        assert response.status_code == status.HTTP_401_UNAUTHORIZED


class TestJWTProtection:
    def test_valid_jwt_access_token_authenticates_events_endpoint(
        self, api_client, regular_user, upcoming_event
    ):
        login_response = api_client.post(
            LOGIN_URL,
            {"username": regular_user.username, "password": "StrongPassword123!"},
            format="json",
        )
        assert login_response.status_code == status.HTTP_200_OK
        access_token = login_response.data["access"]

        auth_client = APIClient()
        auth_client.credentials(HTTP_AUTHORIZATION=f"Bearer {access_token}")
        events_response = auth_client.get(EVENTS_URL)

        assert events_response.status_code == status.HTTP_200_OK
        returned_codes = {item["event_code"] for item in events_response.data}
        assert upcoming_event.event_code in returned_codes

    @pytest.mark.parametrize(
        "auth_header",
        [
            "Bearer invalid.jwt.token",
            "Bearer not-a-valid-token",
        ],
    )
    def test_invalid_bearer_token_returns_401_on_events(self, api_client, auth_header, upcoming_event):
        api_client.credentials(HTTP_AUTHORIZATION=auth_header)

        response = api_client.get(EVENTS_URL)

        assert response.status_code == status.HTTP_401_UNAUTHORIZED
