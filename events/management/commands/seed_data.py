from datetime import timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.utils import timezone

from events.models import Category, Event

User = get_user_model()


class Command(BaseCommand):
    help = "Load sample categories, users and events for testing the API."

    def handle(self, *args, **options):
        org, _ = User.objects.get_or_create(email="organizer@eventhub.com")
        org.set_password("EventHub123!")
        org.save()
        users = []
        for i in range(1, 4):
            u, _ = User.objects.get_or_create(email=f"attendee{i}@eventhub.com")
            u.set_password("EventHub123!")
            u.save()
            users.append(u)

        cats = {}
        for name, slug in [("Web Development", "web-dev"), ("Artificial Intelligence", "ai"),
                           ("Cloud", "cloud")]:
            cats[slug], _ = Category.objects.get_or_create(slug=slug, defaults={"name": name})

        now = timezone.now()
        rows = [
            ("Django Summit", "web-dev", "120.00", 100),
            ("React Basics Webinar", "web-dev", "0.00", 500),
            ("AI Builders Day", "ai", "199.00", 2),
            ("Intro to MLOps", "ai", "35.00", 80),
            ("Kubernetes Deep Dive", "cloud", "250.00", 60),
        ]
        for i, (title, slug, price, cap) in enumerate(rows):
            ev, _ = Event.objects.get_or_create(
                title=title,
                defaults=dict(description=f"{title} - EventHub", location="Bangkok",
                              start_date=now + timedelta(days=7 * (i + 1)),
                              price=Decimal(price), max_capacity=cap,
                              category=cats[slug], organizer=org))
        Event.objects.get(title="AI Builders Day").attendees.set(users)  # 3 > capacity 2
        self.stdout.write(self.style.SUCCESS("Sample data loaded."))
