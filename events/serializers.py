from django.contrib.auth import get_user_model
from rest_framework import serializers

from .models import Category, Event

User = get_user_model()


class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ["id", "name", "slug"]


class OrganizerSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ["id", "email", "first_name", "last_name"]


class EventSerializer(serializers.ModelSerializer):
    # Read side: nested details (served by select_related, no extra queries).
    category_detail = CategorySerializer(source="category", read_only=True)
    organizer_detail = OrganizerSerializer(source="organizer", read_only=True)
    attendee_count = serializers.SerializerMethodField()

    class Meta:
        model = Event
        fields = [
            "id",
            "title",
            "description",
            "location",
            "start_date",
            "price",
            "max_capacity",
            "is_active",
            "category",
            "category_detail",
            "organizer",
            "organizer_detail",
            "attendee_count",
            "created_at",
        ]
        read_only_fields = ["created_at"]

    def get_attendee_count(self, obj):
        # attendees were prefetched, so len() uses the cache (no extra query)
        return len(obj.attendees.all())

    def validate_price(self, value):
        if value < 0:
            raise serializers.ValidationError("Price cannot be negative.")
        return value

    def validate_max_capacity(self, value):
        if value < 1:
            raise serializers.ValidationError("Capacity must be at least 1.")
        return value
