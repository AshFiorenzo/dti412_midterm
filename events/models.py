from django.conf import settings
from django.db import models


class Category(models.Model):
    name = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(max_length=100, unique=True)

    class Meta:
        verbose_name_plural = "categories"
        ordering = ["name"]

    def __str__(self):
        return self.name


class EventQuerySet(models.QuerySet):
    def active(self):
        return self.filter(is_active=True)

    def with_related(self):
        """Fix the N+1 problem.

        select_related   -> single-valued relations (FK): one SQL INNER JOIN.
        prefetch_related -> multi-valued relations (M2M): one extra query,
                            joined in Python memory.
        """
        return self.select_related("category", "organizer").prefetch_related("attendees")


class EventManager(models.Manager):
    def get_queryset(self):
        return EventQuerySet(self.model, using=self._db)

    def active(self):
        return self.get_queryset().active()

    def with_related(self):
        return self.get_queryset().with_related()

    def active_with_details(self):
        """All active events with category, organizer and attendees preloaded."""
        return self.get_queryset().active().with_related()


class Event(models.Model):
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    location = models.CharField(max_length=200, blank=True)
    start_date = models.DateTimeField(db_index=True)
    price = models.DecimalField(max_digits=8, decimal_places=2, default=0, db_index=True)
    max_capacity = models.PositiveIntegerField(default=100)
    is_active = models.BooleanField(default=True, db_index=True)
    category = models.ForeignKey(Category, on_delete=models.PROTECT, related_name="events")
    organizer = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="organized_events"
    )
    attendees = models.ManyToManyField(
        settings.AUTH_USER_MODEL, related_name="registered_events", blank=True
    )
    created_at = models.DateTimeField(auto_now_add=True)

    objects = EventManager()

    class Meta:
        ordering = ["start_date"]

    def __str__(self):
        return self.title
