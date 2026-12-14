from django.contrib.auth.models import AbstractUser
from django.db import models


class Tier(models.TextChoices):
    MEMBER = "member", "일반"
    ADMIN = "admin", "관리자"
    OWNER = "owner", "소유자"
    SYSTEM = "system", "시스템"


class User(AbstractUser):
    tier = models.CharField(max_length=10, choices=Tier.choices, default=Tier.MEMBER)
    roles = models.JSONField(default=list, blank=True)
    token_generation = models.PositiveIntegerField(default=0)
    temp_password_until = models.DateTimeField(null=True, blank=True)
    password_changed_at = models.DateTimeField(null=True, blank=True)

    def bump_generation(self) -> None:
        self.token_generation += 1
        self.save(update_fields=["token_generation"])


class PasswordHistory(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="password_history")
    password_hash = models.CharField(max_length=256)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-id"]
