from django.urls import path, include
from rest_framework.routers import DefaultRouter

from .views import (
    CitizenshipViewSet,
    EventTypeViewSet,
    StudentViewSet,
)

router = DefaultRouter()
router.register(r'students', StudentViewSet, basename='student')
router.register(r'citizenships', CitizenshipViewSet, basename='citizenship')
router.register(r'event-types', EventTypeViewSet, basename='event-type')

# Направляем все сгенерированные роутером URL-адреса в urlpatterns
urlpatterns = [
    path('', include(router.urls)),
]