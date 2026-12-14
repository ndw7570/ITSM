# users/urls.py

from django.urls import path

from .views import (
    AccountActiveView,
    AccountDeleteView,
    TierAssignView,
    AccountEmployeeView,
    AccountListView,
    MeView,
    PasswordChangeView,
    PasswordResetView,
    RoleAssignView,
)

urlpatterns = [
    path("me/", MeView.as_view(), name="me"),
    # 본인이 자기 비밀번호를 바꾼다. 역할을 보지 않는다 —
    # 임시 비밀번호로 막 들어온 계정도 여기는 지나야 한다
    path("password/", PasswordChangeView.as_view(), name="password-change"),
    # 목록(GET)과 발급(POST)이 같은 자리다. 계정을 만드는 문은 하나여야 한다
    path("accounts/", AccountListView.as_view(), name="accounts"),
    path("accounts/<int:pk>/role/", RoleAssignView.as_view(), name="account-role"),
    # 치우는 자리. 퇴사·이직은 아래 active/ 다 — 그쪽이 되돌릴 수 있는 쪽이다
    path("accounts/<int:pk>/", AccountDeleteView.as_view(), name="account-delete"),
    # 잠금 · 다시 열기. 지우지 않는다 — 재입사하면 같은 계정을 다시 연다
    path("accounts/<int:pk>/active/", AccountActiveView.as_view(), name="account-active"),
    # 등급은 역할과 다른 축이다 — 역할은 결재선의 자리, 등급은 그 자리를
    # 전부 가지느냐. 축이 다르면 주소도 가른다
    path("accounts/<int:pk>/tier/", TierAssignView.as_view(), name="account-tier"),

    # 남의 비밀번호를 다시 발급한다. 본인이 바꾸는 길(`password/`)과 다르다 —
    # 현재 비밀번호를 묻지 않으므로 **등급을 높게** 잡는다(super_admin 이상)
    path("accounts/<int:pk>/password/reset/",
         PasswordResetView.as_view(), name="account-password-reset"),
    # 「이 계정이 누구인가」. 역할보다 먼저 정해야 한다
    path("accounts/<int:pk>/employee/", AccountEmployeeView.as_view(), name="account-employee"),
]
