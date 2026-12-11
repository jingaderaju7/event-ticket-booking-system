from datetime import timedelta
from decimal import Decimal

import pytest
from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework.test import APIClient

from events.models import Event


@pytest.fixture
def api_client() -> APIClient:
    """Return an unauthenticated DRF APIClient."""
    return APIClient()


@pytest.fixture
def admin_user():
    """Create and return an admin user."""
    User = get_user_model()
    return User.objects.create_superuser(
        username="adminuser",
        email="admin@example.com",
        password="AdminPassword123!",
    )


@pytest.fixture
def regular_user():
    """Create and return a regular non-admin user."""
    User = get_user_model()
    return User.objects.create_user(
        username="regularuser",
        email="user@example.com",
        password="UserPassword123!",
    )


@pytest.fixture
def admin_client(admin_user) -> APIClient:
    """Return an APIClient authenticated as an admin user."""
    client = APIClient()
    client.force_authenticate(user=admin_user)
    return client


@pytest.fixture
def user_client(regular_user) -> APIClient:
    """Return an APIClient authenticated as a regular user."""
    client = APIClient()
    client.force_authenticate(user=regular_user)
    return client


@pytest.fixture
def upcoming_event() -> Event:
    """Create and return a default upcoming event."""
    return Event.objects.create(
        event_code="EVT-UP-001",
        name="Annual Tech Conference",
        venue="Convention Center",
        category="conference",
        date_time=timezone.now() + timedelta(days=7),
        ticket_price=Decimal("149.99"),
        seats_available=200,
    )
