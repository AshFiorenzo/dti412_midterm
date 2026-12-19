from decimal import Decimal

from django.contrib.auth import get_user_model
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from .models import Category, Event
from .queries import (
    get_active_events_optimized,
    get_cheap_or_webdev_events,
    get_overbooked_events,
)

User = get_user_model()


class BaseData(APITestCase):
    @classmethod
    def setUpTestData(cls):
        cls.org = User.objects.create_user("org@example.com", "pass12345!")
        cls.people = [User.objects.create_user(f"p{i}@example.com", "pass12345!") for i in range(4)]
        cls.web = Category.objects.create(name="Web Dev", slug="web-dev")
        cls.ai = Category.objects.create(name="AI", slug="ai")
        now = timezone.now()
        cls.cheap_ai = Event.objects.create(
            title="Cheap AI", start_date=now, price=Decimal("20.00"), max_capacity=2,
            category=cls.ai, organizer=cls.org)
        cls.pricey_web = Event.objects.create(
            title="Pricey Web", start_date=now, price=Decimal("300.00"),
            category=cls.web, organizer=cls.org)
        cls.pricey_ai = Event.objects.create(
            title="Pricey AI", start_date=now, price=Decimal("300.00"),
            category=cls.ai, organizer=cls.org)
        cls.inactive = Event.objects.create(
            title="Old", start_date=now, price=Decimal("10.00"), is_active=False,
            category=cls.ai, organizer=cls.org)
        cls.cheap_ai.attendees.set(cls.people[:3])  # 3 attendees > capacity 2

    def payload(self, **over):
        data = {
            "title": "New Conf", "description": "d", "location": "Bangkok",
            "start_date": "2027-03-01T09:00:00Z", "price": "99.00", "max_capacity": 50,
            "category": self.web.id, "organizer": self.org.id,
        }
        data.update(over)
        return data


class OrmTests(BaseData):
    def test_user_logs_in_with_email(self):
        self.assertTrue(self.client.login(username="org@example.com", password="pass12345!"))
        self.assertEqual(User.USERNAME_FIELD, "email")

    def test_optimized_query_count_is_constant(self):
        with CaptureQueriesContext(connection) as ctx:
            for e in get_active_events_optimized():
                _ = e.category.name, e.organizer.email, [a.email for a in e.attendees.all()]
        self.assertEqual(len(ctx), 2)

    def test_q_price_or_webdev(self):
        titles = {e.title for e in get_cheap_or_webdev_events()}
        self.assertEqual(titles, {"Cheap AI", "Pricey Web", "Old"})

    def test_f_overbooked(self):
        self.assertEqual([e.title for e in get_overbooked_events()], ["Cheap AI"])


class ApiTests(BaseData):
    list_url = "/api/events/"

    def detail(self, pk):
        return f"/api/events/{pk}/"

    def test_list_200(self):
        r = self.client.get(self.list_url)
        self.assertEqual(r.status_code, status.HTTP_200_OK)
        self.assertEqual(r.data["count"], 4)

    def test_list_query_count_constant(self):
        with CaptureQueriesContext(connection) as ctx:
            self.client.get(self.list_url)
        self.assertLessEqual(len(ctx), 4)  # count + events + attendees prefetch

    def test_create_201(self):
        r = self.client.post(self.list_url, self.payload(), format="json")
        self.assertEqual(r.status_code, status.HTTP_201_CREATED)
        self.assertEqual(r.data["title"], "New Conf")

    def test_create_400_invalid(self):
        r = self.client.post(self.list_url, self.payload(price="-5", max_capacity=0), format="json")
        self.assertEqual(r.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("price", r.data)
        self.assertIn("max_capacity", r.data)

    def test_create_400_missing_fields(self):
        r = self.client.post(self.list_url, {"title": "x"}, format="json")
        self.assertEqual(r.status_code, status.HTTP_400_BAD_REQUEST)

    def test_retrieve_200_and_404(self):
        self.assertEqual(self.client.get(self.detail(self.cheap_ai.pk)).status_code, 200)
        self.assertEqual(self.client.get(self.detail(99999)).status_code, 404)

    def test_put_and_patch_200(self):
        r = self.client.put(self.detail(self.cheap_ai.pk), self.payload(title="Replaced"), format="json")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.data["title"], "Replaced")
        r = self.client.patch(self.detail(self.cheap_ai.pk), {"price": "5.00"}, format="json")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.data["price"], "5.00")

    def test_update_404(self):
        r = self.client.put(self.detail(99999), self.payload(), format="json")
        self.assertEqual(r.status_code, 404)

    def test_delete_204_then_404(self):
        self.assertEqual(self.client.delete(self.detail(self.inactive.pk)).status_code, 204)
        self.assertEqual(self.client.get(self.detail(self.inactive.pk)).status_code, 404)

    def test_filters(self):
        r = self.client.get(self.list_url, {"category": "web-dev"})
        self.assertEqual([e["title"] for e in r.data["results"]], ["Pricey Web"])
        r = self.client.get(self.list_url, {"max_price": "50"})
        self.assertEqual({e["title"] for e in r.data["results"]}, {"Cheap AI", "Old"})
        r = self.client.get(self.list_url, {"search": "pricey", "ordering": "-title"})
        self.assertEqual([e["title"] for e in r.data["results"]], ["Pricey Web", "Pricey AI"])
