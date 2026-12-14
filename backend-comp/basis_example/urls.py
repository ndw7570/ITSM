from django.urls import include, path

urlpatterns = [
    path("api/", include("basis.accounts.urls")),
    path("api/", include("notes.urls")),
]
