from rest_framework import serializers

from workbase.core.models import MODE_ALL, MODE_PARAM

DELETED_FLAG = "is_deleted"


def shows_deleted_flag(request) -> bool:
    if request is None:
        return False
    return request.query_params.get(MODE_PARAM) == MODE_ALL


class SoftDeleteSerializer(serializers.ModelSerializer):
    def get_fields(self):
        fields = super().get_fields()
        if DELETED_FLAG not in fields:
            return fields
        if shows_deleted_flag(self.context.get("request")):
            fields[DELETED_FLAG] = serializers.BooleanField(read_only=True)
        else:
            fields.pop(DELETED_FLAG)
        return fields


class SoftDeletePlainSerializer(serializers.Serializer):
    def to_representation(self, instance):
        data = super().to_representation(instance)
        if not shows_deleted_flag(self.context.get("request")):
            data.pop(DELETED_FLAG, None)
        return data
