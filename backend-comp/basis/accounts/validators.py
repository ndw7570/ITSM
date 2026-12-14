from django.contrib.auth.hashers import check_password
from django.core.exceptions import ValidationError


class PasswordHistoryValidator:
    def __init__(self, keep: int = 3):
        self.keep = keep

    def validate(self, password, user=None):
        if user is None or user.pk is None:
            return
        for entry in user.password_history.all()[: self.keep]:
            if check_password(password, entry.password_hash):
                raise ValidationError(f"최근 {self.keep}개 비밀번호는 다시 쓸 수 없습니다.", code="password_reused")

    def get_help_text(self):
        return f"최근 {self.keep}개 비밀번호는 다시 쓸 수 없습니다."
