from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import ApplicationViewSet, ApplicationNoteViewSet

router = DefaultRouter()
router.register(r'applications', ApplicationViewSet, basename='application')
router.register(r'application-notes', ApplicationNoteViewSet, basename='application-note')

urlpatterns = [
    path('', include(router.urls)),
    path(
        'applications/<int:application_pk>/notes/',
        ApplicationNoteViewSet.as_view({'get': 'list', 'post': 'create'}),
        name='application-notes-list'
    ),
]