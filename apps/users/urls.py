"""
URL-конфигурация приложения users.

Все эндпоинты живут под управлением DefaultRouter — ручных `path(...)`
здесь сознательно нет: они создавали риск коллизии с динамическим
сегментом `users/<pk>/` (см. ТЗ по рефакторингу). На любой неверный
HTTP-метод DRF вернёт 405 Method Not Allowed, не уходя в БД.
"""

from django.urls import include, path
from rest_framework.routers import DefaultRouter

from apps.users.views import UserViewSet

router = DefaultRouter()
router.register('users', UserViewSet, basename='user')

urlpatterns = [
    path('', include(router.urls)),
]
