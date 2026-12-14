from django.conf import settings
from django.db import models

class UserProfile(models.Model):
    """
    로그인 계정의 역할과 직원 연결.

    Django Group 을 쓰지 않는 이유 — Group 은 여러 개가 붙는 구조라
    「역할은 하나」를 DB 가 보장하지 못한다.
    """
    class Tier(models.TextChoices):
        """
        **권한 등급. 역할과 다른 축이다.**

            등급   무엇을 할 수 있나        역할   결재선의 어느 자리인가

        역할은 자리 하나(승인자 · 검토자 · HR · 보안 · 총무)이고, 등급은
        그 자리들을 **전부 가지느냐**다. admin 이상은 모든 역할을 가진다.

        한 단 위가 아랫단을 세운다 — 시스템 관리자가 최고관리자 · 개발자를,
        그들이 관리자를, 관리자가 일반사용자에게 역할을 준다. **자기 등급은
        못 준다.** 권한이 스스로 번식하면 한 번 샌 뒤로 바깥에서 셀 수 없다.

        ★ **최고관리자와 개발자는 서열이 같다**(`tier.RANK`). 권한이 같고
          이름만 다르다 — 업무 총괄과 개발을 **이력에서 가르려고** 둘로 뒀다.
          서열이 같으므로 서로를 세우지 못한다. 그 층을 세우는 것은 시스템
          관리자뿐이다.

        `SYSTEM_ADMIN` 은 Django admin(`/admin/`)까지 열리는 유일한 등급이고
        **하나만 둔다**. 값 자체의 단일 진실은 이 칸이며, `User.is_superuser`
        · `is_staff` 는 `users/tier.py` 가 여기에 맞춰 함께 쓴다.

        저장값 `master` 는 그대로 둔다 — 보이는 이름만 「시스템 관리자」다.
        값을 바꾸면 이미 저장된 행을 전부 옮겨야 하고, 그 사이에 등급을 읽는
        코드가 모르는 값을 보게 된다 (2026-10-16).
        """
        USER = "user", "일반사용자"
        ADMIN = "admin", "관리자"
        SUPER_ADMIN = "super_admin", "최고관리자"
        DEVELOPER = "developer", "개발자"
        SYSTEM_ADMIN = "master", "시스템 관리자"

    class Role(models.TextChoices):
        """
        결재선의 자리 하나. **`ALL` 만 자리가 아니다.**

        `ALL`(전체)은 「모든 역할의 화면을 한꺼번에 본다」는 뜻이고, **개발자
        권한에만** 붙는다. 한때 같은 모양의 「전체 권한」 역할이 모든 계정에
        열려 있었고, 그래서 **같은 발령을 혼자 검토하고 승인**할 수 있었다
        (2026-10-14 에 지웠다).

        지금 다시 두는 이유는 다르다 — 권한은 이미 등급이 정하므로 이 값은
        **화면을 가리지 않는다**는 뜻뿐이다. 관리자에게 주지 않는 것도 그래서다.
        관리자는 전권이지만 화면은 한 역할씩 보게 해서 **직무분리를 눈으로
        유지한다** (2026-10-16 결정).
        """
        HR = "hr", "인사담당"
        REVIEWER = "rev", "검토자"
        APPROVER = "apr", "승인자"
        SECURITY = "sec", "보안담당"
        GENERAL_AFFAIRS = "ga", "총무담당"
        ALL = "all", "전체"

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="profile",
    )
    # 기본값을 두지 않는다 — 지정을 깜빡한 계정이 권한을 얻으면 안 된다
    role = models.CharField(max_length=10, null=True, blank=True, choices=Role.choices)
    # 등급은 반대다 — **기본값이 있어야 한다.** 비어 있으면 「등급 없음」이라는
    # 넷째 상태가 생기고, 판정하는 자리마다 그걸 어느 쪽으로 볼지 갈린다
    tier = models.CharField(
        max_length=20, null=False, default=Tier.USER,
        choices=Tier.choices, db_comment="권한등급",
    )
    # 감사 이력에 「kim.cs」가 아니라 「김철수」가 남게 하려면 필요하다
    employee = models.ForeignKey(
        "hr.Employee", on_delete=models.SET_NULL, null=True, blank=True,
        db_column="employee_id", related_name="user_profiles",
    )

    # ── 임시 비밀번호 ────────────────────────────────────────────────
    # HR 이 접속 계정을 발급하면 서버가 임시 비밀번호를 만들어 **한 번만** 보여
    # 준다. 원문은 어디에도 남지 않는다 — 해시만 있고, 잊으면 재발급이다.
    #
    # 포털 `access_code` 와 다르다. 그쪽은 HR 이 다시 알려 줘야 해서 되돌릴 수
    # 있게 보관하지만, **로그인 비밀번호는 그러면 안 된다.**
    must_change_password = models.BooleanField(
        default=False, db_comment="임시비밀번호여부(최초로그인시변경필요)",
    )
    # 지나면 로그인 자체를 거절한다. 전달이 늦어져 떠도는 값이 되면 안 된다
    temp_password_expires_at = models.DateTimeField(
        null=True, blank=True, db_comment="임시비밀번호만료일시",
    )

    class Meta:
        db_table = "user_profiles"

    def __str__(self):
        return f"{self.user.username} ({self.role or '역할없음'})"