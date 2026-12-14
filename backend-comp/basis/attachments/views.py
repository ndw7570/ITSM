from django.http import FileResponse
from rest_framework import serializers
from rest_framework.parsers import MultiPartParser
from rest_framework.views import APIView

from basis.attachments import service
from basis.errors import Invalid, NotFound, ok


class AttachmentSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    original_name = serializers.CharField()
    content_type = serializers.CharField()
    size = serializers.IntegerField()
    created_at = serializers.DateTimeField()


class AttachmentListView(APIView):
    parser_classes = [MultiPartParser]

    def get(self, request, target_type, target_id):
        target, _ = service.owner_for(request.user, target_type, target_id)
        rows = service.attachments_of(target).order_by("-id")
        return ok(AttachmentSerializer(rows, many=True).data)

    def post(self, request, target_type, target_id):
        target, prefix = service.owner_for(request.user, target_type, target_id)
        upload = request.FILES.get("file")
        if upload is None:
            raise Invalid("file_required", "파일이 필요합니다.", fields={"file": ["필요합니다."]})
        attachment = service.attach(request.user, target, prefix, upload)
        return ok(AttachmentSerializer(attachment).data, status=201)


class AttachmentDownloadView(APIView):
    def get(self, request, target_type, target_id, attachment_id):
        target, _ = service.owner_for(request.user, target_type, target_id)
        attachment = service.attachments_of(target).filter(pk=attachment_id).first()
        if attachment is None:
            raise NotFound()
        return FileResponse(attachment.file.open("rb"), as_attachment=True, filename=attachment.original_name)


class AttachmentDetachView(APIView):
    def post(self, request, target_type, target_id, attachment_id):
        target, prefix = service.owner_for(request.user, target_type, target_id)
        attachment = service.detach(request.user, target, prefix, attachment_id)
        return ok({"id": attachment.pk})
