from django.urls import path
from rest_framework.routers import SimpleRouter

from basis.accounts import commands as c
from basis.accounts.views import AccountViewSet, LoginView, RefreshView
from basis.views import command_view

router = SimpleRouter()
router.register("accounts", AccountViewSet, basename="account")

urlpatterns = [
    path("auth/login/", LoginView.as_view()),
    path("auth/refresh/", RefreshView.as_view()),
    path("auth/logout/", command_view(c.Logout, with_target=False)),
    path("auth/logout-all/", command_view(c.LogoutAll, with_target=False)),
    path("auth/password/", command_view(c.ChangePassword, with_target=False)),
    path("accounts/create/", command_view(c.CreateAccount, with_target=False)),
    path("accounts/<int:pk>/reset-password/", command_view(c.ResetPassword, with_target=True)),
    path("accounts/<int:pk>/lock/", command_view(c.LockAccount, with_target=True)),
    path("accounts/<int:pk>/unlock/", command_view(c.UnlockAccount, with_target=True)),
    path("accounts/<int:pk>/tier/", command_view(c.SetTier, with_target=True)),
    path("accounts/<int:pk>/roles/", command_view(c.SetRoles, with_target=True)),
    *router.urls,
]
