from django.urls import path

from basis.attachments.views import AttachmentDetachView, AttachmentDownloadView, AttachmentListView

urlpatterns = [
    path("attachments/<str:target_type>/<str:target_id>/", AttachmentListView.as_view()),
    path("attachments/<str:target_type>/<str:target_id>/<int:attachment_id>/download/", AttachmentDownloadView.as_view()),
    path("attachments/<str:target_type>/<str:target_id>/<int:attachment_id>/detach/", AttachmentDetachView.as_view()),
]
