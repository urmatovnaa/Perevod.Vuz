"""
URL configuration for Perevod project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/6.0/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import include, path
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView
from rest_framework_simplejwt.views import TokenRefreshView

from apps.users.admin_account import my_account_view
from apps.users.views import CustomTokenObtainPairView


# Формируем списки путей для версии v1
api_v1_urlpatterns = [
    path('', include('apps.users.urls')),
    path('', include('apps.students.urls')),
    path('', include('apps.applications.urls')),
    path('', include('apps.voting.urls')),
    path('', include('apps.university.urls')),
]


urlpatterns = [
    path('admin/account/', admin.site.admin_view(my_account_view), name='admin_account'),
    path("admin/", admin.site.urls),
    
    path('api/v1/', include(api_v1_urlpatterns)),

    path("api/v1/auth/token/", CustomTokenObtainPairView.as_view(), name="token_obtain_pair"),
    path("api/v1/auth/token/refresh/", TokenRefreshView.as_view(), name="token_refresh"),
    
    # OpenAPI / Swagger
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path("api/docs/", SpectacularSwaggerView.as_view(url_name="schema"), name="swagger-ui"),
]
