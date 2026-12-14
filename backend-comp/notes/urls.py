from django.urls import path
from rest_framework.routers import SimpleRouter

from basis.views import command_view
from notes.commands import ApproveNote, SubmitNote, crud
from notes.views import NoteViewSet

router = SimpleRouter()
router.register("notes", NoteViewSet, basename="note")

urlpatterns = [
    path("notes/create/", command_view(crud["create"], with_target=False)),
    path("notes/<int:pk>/update/", command_view(crud["update"], with_target=True)),
    path("notes/<int:pk>/delete/", command_view(crud["delete"], with_target=True)),
    path("notes/<int:pk>/submit/", command_view(SubmitNote, with_target=True)),
    path("notes/<int:pk>/approve/", command_view(ApproveNote, with_target=True)),
    *router.urls,
]
