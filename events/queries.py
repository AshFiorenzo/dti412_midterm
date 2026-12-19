"""Task 3: ORM performance tuning and advanced lookups."""
from decimal import Decimal

from django.db.models import Count, F, Q

from .models import Event


def get_active_events_optimized():
    """Active events + category + organizer (+ attendees) with a constant query count.

    Without optimization, reading event.category.name and event.organizer.email
    for N events costs 1 + 2N queries (the N+1 problem).

    - select_related("category", "organizer"): FK relations, resolved with a
      single SQL INNER JOIN, so no per-row query.
    - prefetch_related("attendees"): many-to-many relation, fetched with ONE
      extra query and joined in Python memory.

    Total: 2 queries no matter how many events exist.
    """
    return Event.objects.active_with_details()


def get_cheap_or_webdev_events():
    """Events where price < $50.00 OR the category slug is 'web-dev' (Q objects)."""
    return Event.objects.with_related().filter(
        Q(price__lt=Decimal("50.00")) | Q(category__slug="web-dev")
    )


def get_overbooked_events():
    """Events where registered attendees exceed max_capacity (F expression).

    F("max_capacity") lets the database compare the two columns in SQL instead
    of loading every event into Python. The attendee count is annotated first
    because attendees is a many-to-many relation.
    """
    return Event.objects.annotate(attendee_count=Count("attendees")).filter(
        attendee_count__gt=F("max_capacity")
    )
