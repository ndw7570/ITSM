from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView, TokenVerifyView

from workbase.accounts import views

urlpatterns = [
    path("auth/login/", views.LoginView.as_view(), name="token_obtain_pair"),
    path("auth/refresh/", TokenRefreshView.as_view(), name="token_refresh"),
    path("auth/verify/", TokenVerifyView.as_view(), name="token_verify"),
    path("me/", views.MeView.as_view(), name="me"),
    path("password/", views.PasswordChangeView.as_view(), name="password-change"),
    path("accounts/", views.AccountListView.as_view(), name="accounts"),
    path("accounts/<int:pk>/", views.AccountDeleteView.as_view(), name="account-delete"),
    path("accounts/<int:pk>/profile/", views.AccountProfileView.as_view(), name="account-profile"),
    path("accounts/<int:pk>/role/", views.RoleAssignView.as_view(), name="account-role"),
    path("accounts/<int:pk>/tier/", views.TierAssignView.as_view(), name="account-tier"),
    path("accounts/<int:pk>/active/", views.AccountActiveView.as_view(), name="account-active"),
    path("accounts/<int:pk>/password/reset/", views.PasswordResetView.as_view(), name="account-password-reset"),
]
