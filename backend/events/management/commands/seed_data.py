from datetime import timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from events.models import Event


class Command(BaseCommand):
    """Idempotently seed demo admin/user accounts and sample upcoming events."""

    help = "Seed demo users and upcoming events for local development."

    @transaction.atomic
    def handle(self, *args, **options) -> None:
        User = get_user_model()

        admin_user, admin_created = User.objects.get_or_create(
            username="admin",
            defaults={
                "email": "admin@example.com",
                "is_staff": True,
                "is_superuser": True,
            },
        )
        if admin_created:
            admin_user.set_password("AdminPass123!")
            admin_user.save()

        demo_user, user_created = User.objects.get_or_create(
            username="demo_user",
            defaults={
                "email": "user@example.com",
                "is_staff": False,
                "is_superuser": False,
            },
        )
        if user_created:
            demo_user.set_password("UserPass123!")
            demo_user.save()

        now = timezone.now().replace(minute=0, second=0, microsecond=0)
        seed_events = [
            {
                "event_code": "EVT-SEED-001",
                "name": "Neon Horizons Live Tour",
                "venue": "Madison Square Garden",
                "category": Event.Category.CONCERT,
                "date_time": now + timedelta(days=5, hours=20),
                "ticket_price": Decimal("85.00"),
                "seats_available": 120,
            },
            {
                "event_code": "EVT-SEED-002",
                "name": "Global Cloud & AI Summit",
                "venue": "Moscone Convention Center",
                "category": Event.Category.CONFERENCE,
                "date_time": now + timedelta(days=10, hours=9),
                "ticket_price": Decimal("249.00"),
                "seats_available": 250,
            },
            {
                "event_code": "EVT-SEED-003",
                "name": "Championship Premier Finals",
                "venue": "National Olympic Stadium",
                "category": Event.Category.SPORTS,
                "date_time": now + timedelta(days=14, hours=18),
                "ticket_price": Decimal("110.00"),
                "seats_available": 0,  # Sold out event to exercise disabled UI state
            },
            {
                "event_code": "EVT-SEED-004",
                "name": "Phantom of the Grand Stage",
                "venue": "Royal Opera Playhouse",
                "category": Event.Category.THEATRE,
                "date_time": now + timedelta(days=18, hours=19),
                "ticket_price": Decimal("95.50"),
                "seats_available": 64,
            },
            {
                "event_code": "EVT-SEED-005",
                "name": "Midnight Acoustic Sessions",
                "venue": "Blue Note Arena",
                "category": Event.Category.CONCERT,
                "date_time": now + timedelta(days=22, hours=21),
                "ticket_price": Decimal("55.00"),
                "seats_available": 45,
            },
            {
                "event_code": "EVT-SEED-006",
                "name": "Frontend Architecture Forum",
                "venue": "Tech Innovation Hub",
                "category": Event.Category.CONFERENCE,
                "date_time": now + timedelta(days=28, hours=10),
                "ticket_price": Decimal("140.00"),
                "seats_available": 180,
            },
        ]

        created_events = 0
        for event_data in seed_events:
            _, created = Event.objects.get_or_create(
                event_code=event_data["event_code"],
                defaults=event_data,
            )
            if created:
                created_events += 1

        self.stdout.write(
            self.style.SUCCESS(
                f"Seed complete: admin={'created' if admin_created else 'exists'}, "
                f"demo_user={'created' if user_created else 'exists'}, "
                f"new_events={created_events}/{len(seed_events)}."
            )
        )
