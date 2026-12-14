"""
역할 판정의 유일한 자리.

같은 2줄(`if is_superuser: return` + `role_of(user) not in allowed`)이 여덟 벌
복사돼 있었다. 다섯은 글자까지 같고, `recruitment.py` 만 다른 예외를 던졌다.
`users/roles.py` 맨 위에 「두 곳에 따로 두면 기본값이 갈라진다 — 실제로
갈라져 있었다」고 적어 둔 일이 그대로 다시 벌어진 상태였다.

여기서 보는 것은 **그 한 자리가 여덟 벌과 같은 답을 내는가** 다.
"""
from django.contrib.auth import get_user_model
from django.test import TestCase

from users.models import UserProfile
from users.roles import grantable_roles, has_role
from users.tier import grantable_tiers

User = get_user_model()


def user(role=None, tier=UserProfile.Tier.USER) -> User:
    """
    **전권은 이제 등급이다.** 전에는 `is_superuser=True` 로 만들었는데, 그
    불리언은 Django 퍼미션 축이고 지금은 마스터만 갖는다 (2026-10-15).
    """
    u = User.objects.create(username=f"hr-{role}-{tier}")
    UserProfile.objects.create(user=u, role=role, tier=tier)
    return u


class HasRoleTest(TestCase):
    def test_matching_role_passes(self):
        self.assertTrue(has_role(user(UserProfile.Role.REVIEWER), ("rev",)))

    def test_other_role_is_blocked(self):
        self.assertFalse(has_role(user(UserProfile.Role.HR), ("rev",)))

    def test_no_role_is_blocked(self):
        """로그인은 됐지만 아직 역할을 못 받은 계정. 열어 주면 전 직원 정보를 읽는다"""
        self.assertFalse(has_role(user(), ("rev",)))

    def test_an_admin_tier_passes_everything(self):
        """**모든 역할을 가진다.** 대신 감사 이력에 `system` 으로 남는다"""
        boss = user(tier=UserProfile.Tier.ADMIN)
        self.assertTrue(has_role(boss, ("rev",)))
        self.assertTrue(has_role(boss, ("hr",)))

    def test_an_admin_tier_passes_even_an_empty_table(self):
        """
        `NO_ONE` 은 「아무 역할도 못 지나간다」지 「등급도 막는다」가 아니다.
        막으려면 그 계정의 등급을 내리는 것이 맞지, 여기서 가를 일이 아니다.
        """
        self.assertTrue(has_role(user(tier=UserProfile.Tier.ADMIN), ()))

    def test_nobody_else_passes_an_empty_table(self):
        self.assertFalse(has_role(user(UserProfile.Role.HR), ()))

    def test_anonymous_is_blocked(self):
        from django.contrib.auth.models import AnonymousUser

        self.assertFalse(has_role(AnonymousUser(), ("hr",)))

    def test_none_is_blocked(self):
        """인증을 거치지 않는 경로(배치·커맨드)가 user 없이 부를 수 있다"""
        self.assertFalse(has_role(None, ("hr",)))


class GrantChainTest(TestCase):
    """
    **세우는 일은 등급의 일이다** (2026-10-15).

    전에는 역할이 역할을 줬다 — 승인자가 HR 을 주고, 승인자가 승인자까지
    임명할 수 있었다. 역할 표 하나가 「결재선의 자리」와 「누가 누구를
    세우나」 둘을 뜻하면 반드시 그렇게 샌다.
    """

    def who(self, name, role=None, tier=UserProfile.Tier.USER):
        u = User.objects.create_user(username=name, password="x")
        UserProfile.objects.create(user=u, role=role, tier=tier)
        return u

    def test_a_role_without_a_tier_grants_nothing(self):
        for role in (UserProfile.Role.APPROVER, UserProfile.Role.REVIEWER,
                     UserProfile.Role.HR):
            self.assertEqual(grantable_roles(self.who(f"c-{role}", role)), (), role)

    def test_an_admin_grants_every_role(self):
        """주는 쪽의 자격이다 — **받는 쪽이 받을 수 있나**는 따로 본다"""
        boss = self.who("c-admin", tier=UserProfile.Tier.ADMIN)

        for role in UserProfile.Role.values:
            self.assertIn(role, grantable_roles(boss), role)

    def test_the_all_role_goes_to_the_two_upper_working_tiers(self):
        """
        「전체」는 자리가 아니라 **화면을 안 가린다**는 뜻이다.

        ★ 전에는 **개발자만** 받았다 (2026-11-02 에 바꿈). 머리글의 역할 칸이
          역할 부여와 같은 기능이 되면서, 최고관리자가 받을 역할이 하나도
          없어 **아무것도 못 고르는 자리**가 됐다.

          관리자는 여전히 안 받는다 — 화면을 한 역할씩 보게 해서 직무분리를
          눈으로 유지하려는 것이다 (2026-10-16 결정).
        """
        from users.roles import assignable_roles

        for t in (UserProfile.Tier.DEVELOPER, UserProfile.Tier.SUPER_ADMIN):
            self.assertIn(UserProfile.Role.ALL, assignable_roles(t), t)
        for t in (UserProfile.Tier.USER, UserProfile.Tier.ADMIN):
            self.assertNotIn(UserProfile.Role.ALL, assignable_roles(t), t)

    def test_a_system_admin_receives_no_role(self):
        """
        **업무를 보는 자리가 아니다.** 체계를 운영하는 자리(Django admin ·
        등급 세우기)라 결재선에 설 일이 없다. 업무용 계정과 운영용 계정을
        가르는 것은 일반 원칙이다 — `docs/PERMISSION_TIERS.md` 4-1.

        ★ 한때 최고관리자도 여기 같이 있었다 (2026-11-02 에 갈랐다).
          그쪽은 업무를 보는 자리라 역할을 영영 못 바꾸면 안 된다.
        """
        from users.roles import assignable_roles

        self.assertEqual(assignable_roles(UserProfile.Tier.SYSTEM_ADMIN), ())
        for t in UserProfile.Tier.values:
            if t != UserProfile.Tier.SYSTEM_ADMIN:
                self.assertTrue(assignable_roles(t), t)

    def test_an_admin_cannot_set_a_tier_of_its_own(self):
        """등급은 **자기보다 낮은 것만** 준다 — 자기 등급을 주면 번식한다"""
        boss = self.who("c-admin2", tier=UserProfile.Tier.ADMIN)

        self.assertEqual(grantable_tiers(boss), (UserProfile.Tier.USER,))

    def test_a_super_admin_sets_admin(self):
        boss = self.who("c-super", tier=UserProfile.Tier.SUPER_ADMIN)

        self.assertIn(UserProfile.Tier.ADMIN, grantable_tiers(boss))
        self.assertNotIn(UserProfile.Tier.SUPER_ADMIN, grantable_tiers(boss))

    def test_a_system_admin_sets_the_upper_tiers(self):
        """최고관리자와 개발자는 **시스템 관리자만** 세운다 — 서열이 같아 서로 못 세운다"""
        boss = self.who("c-sysadmin", tier=UserProfile.Tier.SYSTEM_ADMIN)

        self.assertIn(UserProfile.Tier.SUPER_ADMIN, grantable_tiers(boss))
        self.assertIn(UserProfile.Tier.DEVELOPER, grantable_tiers(boss))
        self.assertNotIn(UserProfile.Tier.SYSTEM_ADMIN, grantable_tiers(boss))

    def test_a_developer_and_a_super_admin_cannot_set_each_other(self):
        """권한이 같다 = 서열이 같다. 자기 등급은 못 준다"""
        dev = self.who("c-dev", tier=UserProfile.Tier.DEVELOPER)
        sup = self.who("c-sup2", tier=UserProfile.Tier.SUPER_ADMIN)

        for boss in (dev, sup):
            self.assertNotIn(UserProfile.Tier.DEVELOPER, grantable_tiers(boss))
            self.assertNotIn(UserProfile.Tier.SUPER_ADMIN, grantable_tiers(boss))

    def test_a_developer_has_the_same_power_as_a_super_admin(self):
        from users.tier import rank_of

        self.assertEqual(
            rank_of(self.who("c-dev2", tier=UserProfile.Tier.DEVELOPER)),
            rank_of(self.who("c-sup3", tier=UserProfile.Tier.SUPER_ADMIN)),
        )

    def test_a_plain_user_sets_nothing(self):
        self.assertEqual(grantable_tiers(self.who("c-user")), ())
