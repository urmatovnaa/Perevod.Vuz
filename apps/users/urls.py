from django.urls import include, path
from rest_framework.routers import DefaultRouter

from apps.users.views import (
    ChangePasswordView,
    CompleteRegistrationView,
    UserViewSet,
)

router = DefaultRouter()
router.register('users', UserViewSet, basename='user')

urlpatterns = [
    # ВАЖНО: явные пути ДОЛЖНЫ идти выше include(router.urls), иначе DRF-роутер
    # перехватит /users/complete-registration/ как /users/<pk>/ и отдаст 404/405.
    path(
        'users/complete-registration/',
        CompleteRegistrationView.as_view(),
        name='complete-registration',
    ),
    path('auth/change-password/', ChangePasswordView.as_view(), name='change-password'),
    path('', include(router.urls)),
]
