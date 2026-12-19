from django_filters import rest_framework as filters
from rest_framework import viewsets

from .models import Category, Event
from .serializers import CategorySerializer, EventSerializer


class EventFilter(filters.FilterSet):
    category = filters.CharFilter(field_name="category__slug")
    min_price = filters.NumberFilter(field_name="price", lookup_expr="gte")
    max_price = filters.NumberFilter(field_name="price", lookup_expr="lte")
    starts_after = filters.IsoDateTimeFilter(field_name="start_date", lookup_expr="gte")
    starts_before = filters.IsoDateTimeFilter(field_name="start_date", lookup_expr="lte")

    class Meta:
        model = Event
        fields = ["category", "is_active", "organizer", "min_price", "max_price"]


class CategoryViewSet(viewsets.ModelViewSet):
    queryset = Category.objects.all()
    serializer_class = CategorySerializer


class EventViewSet(viewsets.ModelViewSet):
    """Full CRUD for events.

    GET    /api/events/        list (filter, search, order, paginate)
    POST   /api/events/        create
    GET    /api/events/{id}/   retrieve
    PUT    /api/events/{id}/   update
    PATCH  /api/events/{id}/   partial update
    DELETE /api/events/{id}/   delete
    """

    # Optimized queryset: select_related (FKs) + prefetch_related (M2M)
    queryset = Event.objects.with_related()
    serializer_class = EventSerializer
    filterset_class = EventFilter
    search_fields = ["title", "description", "location"]
    ordering_fields = ["price", "start_date", "title", "created_at"]
