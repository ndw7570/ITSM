"""
역할별 테스트 계정.

권한을 켜면 계정 하나로는 아무 화면도 검증할 수 없다. 프론트의 역할 버튼이
더는 통하지 않기 때문이다.

fixture 로 두지 않는다 — 비밀번호 해시가 저장소에 남는다.
"""
import os

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError

from users.models import UserProfile

User = get_user_model()


class Command(BaseCommand):
    help = "역할별 테스트 계정을 만든다. 여러 번 돌려도 같은 결과다"

    def handle(self, *args, **options):
        password = os.environ.get("SEED_ROLE_PASSWORD")
        if not password:
            raise CommandError("SEED_ROLE_PASSWORD 가 없습니다. .env 에 넣어 주세요")

        for role in settings.ROLES:
            username = f"test_{role}"
            user, created = User.objects.get_or_create(username=username)
            if created:
                user.set_password(password)
                user.save(update_fields=["password"])
            UserProfile.objects.update_or_create(user=user, defaults={"role": role})
            self.stdout.write(f"{'생성' if created else '확인'} {username} ({role})")
