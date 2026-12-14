"""
URL configuration for core project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.0/topics/http/urls/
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
from django.urls import path, include
from drf_spectacular.views import (
    SpectacularAPIView,
    SpectacularSwaggerView,
    SpectacularRedocView,
)
from rest_framework_simplejwt.views import (
    TokenRefreshView,
    TokenVerifyView,
)
from users.views import LogoutView, ThrottledTokenObtainPairView
from django.urls import path

urlpatterns = [
    path("admin/", admin.site.urls),
    # 마운트 지점에 슬래시를 둔다. 하위 경로가 '/' 로 시작하면 Django 가 W002 를 낸다
    path("api/hr/", include("hr.urls"),),

    # 입사자 포털 — 로그인이 없다. 인증 체계가 달라 경로를 나눠 둔다
    path("api/portal/", include("hr.portal.urls")),

    # 밖으로 나가는 자리. **묶음을 가른다** - 내부 업무(`api/hr`)와 섞으면
    # 다음 사람이 「여기도 칸 하나 추가하지」를 한다. 막는 방식도 다르다
    # (연동 키 · `hr/integration/auth.py`)
    path("api/integration/", include("hr.integration.urls")),

    # LogIn ULR
    path("users/", include("users.urls")),
    path("users/auth/login/", ThrottledTokenObtainPairView.as_view(), name="token_obtain_pair"),
    path("users/auth/refresh/", TokenRefreshView.as_view(), name="token_refresh"),
    path("users/auth/logout/", LogoutView.as_view(), name="logout"),
    path("users/auth/verify/", TokenVerifyView.as_view(), name="token_verify"),

    # OpenAPI 스키마(JSON)
    path("schema/", SpectacularAPIView.as_view(), name="schema"),
    # Swagger UI
    path("docs/", SpectacularSwaggerView.as_view(url_name="schema"), name="swagger-ui"),
    # Redoc
    path("redoc/", SpectacularRedocView.as_view(url_name="schema"), name="redoc"),
]