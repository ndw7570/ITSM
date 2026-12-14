"""
권한 등급 (2026-10-15 매트릭스).

**등급과 역할은 다른 축이다.**

    등급   무엇을 할 수 있나        역할   결재선의 어느 자리인가

    시스템 관리자      Django admin(/admin/)까지. 하나만 둔다 (저장값 master)
    최고관리자 · 개발자  앱 안에서 모든 역할. **서열이 같다**
    admin        앱 안에서 모든 역할 ← 여기까지가 「전체 권한」
    user         받은 역할 하나만

**한 단 위가 아랫단을 세운다.** 자기 등급은 못 준다 — 권한이 스스로 번식하면
한 번 샌 뒤로 바깥에서 몇 개인지 셀 수 없고, 거두려 해도 어디서부터인지 모른다.

전에는 이 자리가 `is_superuser` 참/거짓 하나였다. 그래서 `admin` 을 표현할
방법이 없었고, 전권을 받은 계정이 다음 전권을 세울 수 있었다.
"""
from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase

from hr.models.common.audit import AuditEntry
from hr.models.employee.employee import Employee
from users import tier as tier_svc
from users.models import UserProfile

User = get_user_model()
Tier = UserProfile.Tier


def who(name: str, tier=Tier.USER, role=None, active=True, person=True) -> User:
    """`person` 은 사원 연결 — 역할을 주려면 **누구인지 먼저** 정해야 한다"""
    user = User.objects.create_user(username=name, password="x", is_active=active)
    UserProfile.objects.create(
        user=user, role=role,
        employee=(Employee.objects.create(employee_name=name, is_deleted=False)
                  if person else None),
    )
    tier_svc.set_tier(user, tier)
    user.refresh_from_db()
    return user


class ChainTest(APITestCase):
    """누가 누구를 세우나"""

    def setUp(self):
        self.master = who("t-master", Tier.SYSTEM_ADMIN)
        self.super_admin = who("t-super", Tier.SUPER_ADMIN)
        self.admin = who("t-admin", Tier.ADMIN)
        self.user = who("t-user", role=UserProfile.Role.HR)

    def patch(self, actor, target, tier):
        self.client.force_authenticate(actor)
        return self.client.patch(
            f"/users/accounts/{target.pk}/tier/", {"tier": tier}, format="json",
        )

    def test_a_master_sets_a_super_admin(self):
        res = self.patch(self.master, self.user, Tier.SUPER_ADMIN)

        self.assertEqual(res.status_code, 200, res.data)
        self.assertEqual(tier_svc.tier_of(User.objects.get(pk=self.user.pk)),
                         Tier.SUPER_ADMIN)

    def test_a_super_admin_sets_an_admin(self):
        res = self.patch(self.super_admin, self.user, Tier.ADMIN)

        self.assertEqual(res.status_code, 200, res.data)

    def test_a_super_admin_cannot_set_another_super_admin(self):
        """자기 등급을 주면 권한이 스스로 번식한다"""
        res = self.patch(self.super_admin, self.user, Tier.SUPER_ADMIN)

        self.assertEqual(res.status_code, 403)
        self.assertIn("낮은 권한", res.data["detail"])

    def test_an_admin_cannot_set_an_admin(self):
        res = self.patch(self.admin, self.user, Tier.ADMIN)

        self.assertEqual(res.status_code, 403)

    def test_an_admin_may_still_push_someone_down_to_user(self):
        """아래로는 그대로다 — 막은 것은 자기 등급 이상뿐이다"""
        other = who("t-other", Tier.USER, role=UserProfile.Role.HR)

        self.assertEqual(self.patch(self.admin, other, Tier.USER).status_code, 409)

    def test_a_plain_user_sets_nothing(self):
        res = self.patch(self.user, self.admin, Tier.USER)

        self.assertEqual(res.status_code, 403)

    def test_nobody_sets_their_own(self):
        """스스로 내리면 되돌릴 사람이 없다"""
        res = self.patch(self.master, self.master, Tier.USER)

        self.assertEqual(res.status_code, 403)

    def test_an_upper_tier_cannot_be_pushed_down(self):
        """
        주는 등급만 보면 master 를 user 로 내리는 길이 열려 있다 —
        **대상의 등급도 봐야** 한다
        """
        res = self.patch(self.super_admin, self.master, Tier.USER)

        self.assertEqual(res.status_code, 403)
        self.assertEqual(tier_svc.tier_of(User.objects.get(pk=self.master.pk)),
                         Tier.SYSTEM_ADMIN)

    def test_the_last_master_is_held(self):
        other = who("t-master2", Tier.SYSTEM_ADMIN)

        # 둘이면 내려간다
        self.assertEqual(self.patch(other, self.master, Tier.USER).status_code, 200)
        # 하나 남으면 자기 자신뿐이라 「자기 것은 못 바꾼다」가 먼저 막는다
        self.assertEqual(self.patch(other, other, Tier.USER).status_code, 403)
        self.assertEqual(
            UserProfile.objects.filter(tier=Tier.SYSTEM_ADMIN).count(), 1,
        )

    def test_setting_it_to_what_it_already_is_is_refused(self):
        res = self.patch(self.master, self.admin, Tier.ADMIN)

        self.assertEqual(res.status_code, 409)
        self.assertIn("이미", res.data["detail"])

    def test_a_locked_account_cannot_be_raised(self):
        """올려도 못 들어오면 「권한은 있는데 닫힌」 계정이 된다"""
        locked = who("t-locked", Tier.USER, active=False)

        res = self.patch(self.master, locked, Tier.ADMIN)

        self.assertEqual(res.status_code, 409)

    def test_it_lands_in_the_audit_trail(self):
        self.patch(self.master, self.user, Tier.ADMIN)

        # 이력도 사람이 읽는 말을 쓴다 — 화면이 「권한」이라고 적어 두고
        # 이력만 「등급」이면 같은 일을 두 이름으로 부르게 된다
        entry = AuditEntry.objects.filter(action="권한 변경").latest("occurred_at")
        self.assertIn("t-user", entry.detail)
        self.assertIn("관리자", entry.detail)


class FullPowerTest(APITestCase):
    """**admin 이상은 모든 역할을 가진다** — 「검사를 건너뛴다」가 아니다"""

    def test_an_admin_holds_every_role(self):
        from users.roles import has_role

        boss = who("fp-admin", Tier.ADMIN)

        for allowed in ((), ("hr",), ("apr", "rev")):
            self.assertTrue(has_role(boss, allowed), allowed)

    def test_a_user_holds_only_their_own(self):
        from users.roles import has_role

        person = who("fp-user", Tier.USER, role=UserProfile.Role.HR)

        self.assertTrue(has_role(person, ("hr",)))
        self.assertFalse(has_role(person, ("apr",)))

    def test_django_admin_opens_for_the_master_only(self):
        self.assertFalse(who("fp-a", Tier.ADMIN).is_staff)
        self.assertFalse(who("fp-s", Tier.SUPER_ADMIN).is_staff)
        self.assertTrue(who("fp-m", Tier.SYSTEM_ADMIN).is_staff)

    def test_the_two_axes_never_drift(self):
        """
        **등급 칸과 Django 불리언이 어긋나면 여기서 운다.**

        `set_tier()` 가 둘을 함께 쓰므로 평소에는 같다. 누가 한쪽만 쓰는 길을
        내면 앱은 전권인데 `/admin/` 은 닫혀 있거나 그 반대가 된다.
        """
        for tier in (Tier.USER, Tier.ADMIN, Tier.SUPER_ADMIN, Tier.SYSTEM_ADMIN):
            person = who(f"drift-{tier}", tier)

            self.assertEqual(tier_svc.tier_of(person), tier)
            # **마스터만** Django 불리언을 받는다 — 그쪽은 퍼미션 축이라
            # 겹쳐 두면 등급을 우회하는 뒷문이 된다
            self.assertEqual(person.is_superuser, tier == Tier.SYSTEM_ADMIN, tier)
            self.assertEqual(person.is_staff, tier == Tier.SYSTEM_ADMIN, tier)

    def test_a_lone_is_superuser_flag_grants_nothing(self):
        """
        `is_superuser` 만 참인 계정은 등급 체계가 만들지 않는다 — 누가 DB 를
        직접 만진 자국이다. 권한으로 읽어 주면 등급을 우회하는 뒷문이 된다.
        """
        poked = User.objects.create_user(username="poked", password="x",
                                         is_superuser=True)
        UserProfile.objects.create(user=poked)

        self.assertEqual(tier_svc.tier_of(poked), Tier.USER)

    def test_a_createsuperuser_account_is_not_stranded(self):
        """
        `manage.py createsuperuser` 는 `UserProfile` 을 모른다.

        등급 칸만 보면 그 계정은 `user` 라 **부팅용 계정이 앱에서 죽는다.**
        Django 불리언을 바닥값으로 읽는 이유다.
        """
        boot = User.objects.create_superuser(username="boot", password="x")

        self.assertEqual(tier_svc.tier_of(boot), Tier.SYSTEM_ADMIN)


class RoleChangeAcrossTiersTest(APITestCase):
    """
    **윗등급의 역할은 못 바꾼다** (2026-10-15 보고).

    전에는 `_guard` 맨 위에 「전권이면 통과」가 있어서 그 아래 검사가 전부
    죽어 있었다 — 관리자가 마스터의 역할도, **자기 역할도** 바꿀 수 있었다.
    전체 권한은 「모든 역할을 가진다」는 뜻이지 「누구든 건드린다」가 아니다.
    """

    def setUp(self):
        self.master = who("rc-master", Tier.SYSTEM_ADMIN)
        self.super_admin = who("rc-super", Tier.SUPER_ADMIN, role=UserProfile.Role.REVIEWER)
        self.admin = who("rc-admin", Tier.ADMIN, role=UserProfile.Role.HR)
        self.user = who("rc-user", Tier.USER, role=UserProfile.Role.HR)

    def patch(self, actor, target, role="ga"):
        self.client.force_authenticate(actor)
        return self.client.patch(
            f"/users/accounts/{target.pk}/role/", {"role": role}, format="json",
        )

    def test_an_admin_cannot_touch_a_super_admin(self):
        res = self.patch(self.admin, self.super_admin)

        self.assertEqual(res.status_code, 403)
        self.assertIn("높은 권한", res.data["detail"])

    def test_an_admin_cannot_touch_a_master(self):
        self.assertEqual(self.patch(self.admin, self.master).status_code, 403)

    def test_a_super_admin_cannot_touch_a_master(self):
        """관리자가 최고관리자를 못 바꾸는 것과 같은 규칙이다"""
        self.assertEqual(self.patch(self.super_admin, self.master).status_code, 403)

    def test_changing_your_own_role_is_allowed(self):
        """
        **2026-10-30 에 풀었다.** 전에는 「낮춰서 스스로 잠기는 사고」를
        이유로 막았는데, 역할로는 잠기지 않는다 — 이 화면을 여는 자격이
        **등급**이기 때문이다. 자세한 것은 `SelfRoleTest` 에 있다.

        막아 두니 관리자가 하나뿐인 배포에서 막다른 길이 됐다.
        """
        self.assertEqual(self.patch(self.admin, self.admin).status_code, 200)

    def test_a_same_tier_account_can_have_its_role_changed(self):
        """
        **등급이 높다고 역할을 막지 않는다** (2026-10-16).

        전에는 「admin 이상은 모든 역할을 가지니 붙여도 안 바뀐다」며 막았는데,
        역할은 여전히 일을 한다 — 감사 이력의 행위자 역할로 남고, 등급을
        내리면 그게 남는 자리다. 두 축은 독립이다.
        """
        peer = who("rc-admin2", Tier.ADMIN, role=UserProfile.Role.HR)

        res = self.patch(self.admin, peer)

        self.assertEqual(res.status_code, 200, res.data)
        peer.refresh_from_db()
        self.assertEqual(peer.profile.role, UserProfile.Role.GENERAL_AFFAIRS)

    def test_the_plain_path_still_works(self):
        self.assertEqual(self.patch(self.admin, self.user).status_code, 200)


class ListShowsEveryoneTest(APITestCase):
    """
    **윗등급도 목록에 보인다** (2026-10-15 보고).

    전에는 뺐는데, 그러면 최고관리자 화면에서 마스터 계정이 통째로 사라져
    「그 자리가 누구인지」를 알 수 없다. 사람은 계정이 지워진 줄로 읽는다.
    못 바꾸는 줄은 칸마다 그렇게 그리면 된다.
    """

    def test_a_super_admin_sees_the_master(self):
        master = who("ls-master", Tier.SYSTEM_ADMIN)
        boss = who("ls-super", Tier.SUPER_ADMIN)

        self.client.force_authenticate(boss)
        body = self.client.get("/users/accounts/").data
        names = {row["username"] for row in body["results"]}

        self.assertIn(master.username, names)

    def test_an_admin_sees_everyone_above(self):
        who("ls-master2", Tier.SYSTEM_ADMIN)
        who("ls-super2", Tier.SUPER_ADMIN)
        boss = who("ls-admin", Tier.ADMIN)

        self.client.force_authenticate(boss)
        body = self.client.get("/users/accounts/").data

        self.assertEqual(len(body["results"]), 3)


class AssignableRoleTest(APITestCase):
    """
    **받는 쪽 권한이 줄 수 있는 역할을 정한다** (2026-10-16).

        개발자              전체 + 자리 다섯  ← 「전체」는 여기만
        최고관리자 · 관리자   자리 다섯
        일반사용자           자리 다섯
        시스템 관리자        없음 — 사원과 연결하지 않는 자리다

    관리자도 전권이지만 「전체」를 주지 않는다. 화면을 한 역할씩 보게 해서
    직무분리를 **눈으로** 유지하려는 것이다. 개발자는 디버깅 자리라 예외다.
    """

    def setUp(self):
        self.boss = who("ar-boss", Tier.SUPER_ADMIN)

    def patch(self, target, role, actor=None):
        self.client.force_authenticate(actor or self.boss)
        return self.client.patch(
            f"/users/accounts/{target.pk}/role/", {"role": role}, format="json",
        )

    def test_a_developer_may_take_the_all_role(self):
        dev = who("ar-dev", Tier.DEVELOPER, role=UserProfile.Role.HR)

        res = self.patch(dev, UserProfile.Role.ALL)

        self.assertEqual(res.status_code, 200, res.data)
        dev.refresh_from_db()
        self.assertEqual(dev.profile.role, UserProfile.Role.ALL)

    def test_an_admin_may_not(self):
        """전권이지만 화면은 한 역할씩 본다 — 직무분리를 눈으로 유지한다"""
        boss = who("ar-admin", Tier.ADMIN, role=UserProfile.Role.HR)

        res = self.patch(boss, UserProfile.Role.ALL)

        self.assertEqual(res.status_code, 403)
        self.assertIn("전체", res.data["detail"])

    def test_a_plain_user_may_not(self):
        person = who("ar-user", Tier.USER, role=UserProfile.Role.HR)

        self.assertEqual(self.patch(person, UserProfile.Role.ALL).status_code, 403)

    def test_a_super_admin_takes_a_seat_role(self):
        """
        ★ **전에는 403 이었다** (2026-11-02 에 바꿈).

        「늘 전체 권한」을 **빈 목록**으로 표현했더니 최고관리자가 역할을
        영영 못 바꾸게 됐다. 머리글의 역할 칸이 역할 부여와 같은 기능이
        되면서 드러났다 — 그쪽은 **업무를 보는 자리**라 열었다.
        """
        actor = who("ar-top2", Tier.SYSTEM_ADMIN)

        res = self.patch(who("ar-sup", Tier.SUPER_ADMIN), UserProfile.Role.HR,
                         actor=actor)

        self.assertEqual(res.status_code, 200, res.data)

    def test_a_super_admin_takes_the_all_role(self):
        """「늘 전체 권한」을 **고를 수 있는 값**으로 말한다"""
        actor = who("ar-top3", Tier.SYSTEM_ADMIN)

        res = self.patch(who("ar-sup-a", Tier.SUPER_ADMIN), UserProfile.Role.ALL,
                         actor=actor)

        self.assertEqual(res.status_code, 200, res.data)

    def test_a_system_admin_takes_no_role_at_all(self):
        """
        **업무를 보는 자리가 아니다.** 거절 문구가 그렇게 말해야 담당자가
        엉뚱한 곳(사원 연결 · 등급)을 고치지 않는다.
        """
        actor = who("ar-top4", Tier.SYSTEM_ADMIN)

        for role in (UserProfile.Role.HR, UserProfile.Role.ALL):
            res = self.patch(who(f"ar-sys-{role}", Tier.SYSTEM_ADMIN), role,
                             actor=actor)

            self.assertEqual(res.status_code, 403, f"{role}: {res.data}")
            self.assertIn("업무를 보는 자리가 아닙니다", res.data["detail"], role)

    def test_a_stale_role_does_not_leak_into_the_audit_trail(self):
        """
        화면이 「전체 권한」이라고 적어 두고 이력만 「검토자」면 어긋난다.

        권한을 올리기 전에 들고 있던 역할이 칸에 남아 있을 수 있다 — 칸을
        비우지 않고, **읽는 자리에서** 그 자리로 보지 않는다.
        """
        from users.roles import actor_role_of

        boss = who("ar-stale", Tier.SUPER_ADMIN, role=UserProfile.Role.REVIEWER)

        self.assertEqual(boss.profile.role, UserProfile.Role.REVIEWER)
        self.assertEqual(actor_role_of(boss), AuditEntry.ActorRole.SYSTEM)

    def test_the_seats_still_work_everywhere(self):
        """막은 것은 「전체」뿐이다"""
        for name, t in [("ar-s1", Tier.USER), ("ar-s2", Tier.ADMIN),
                        ("ar-s3", Tier.DEVELOPER)]:
            person = who(name, t, role=UserProfile.Role.HR)
            self.assertEqual(
                self.patch(person, UserProfile.Role.REVIEWER).status_code, 200, t,
            )


class SelfRoleTest(APITestCase):
    """
    **자기 역할은 자기가 바꾼다** (2026-10-30 결정).

    ── 왜 풀었나

    전에는 개발자만 빼고 막았다. 이유는 「낮춰서 스스로 잠기는 사고」였는데,
    **역할로는 잠기지 않는다** — 이 화면을 여는 자격이 `grantable_roles` 이고
    그건 **등급이 정한다**(`admin` 이상이면 전부). 역할을 무엇으로 바꾸든
    등급이 그대로라 되돌릴 길이 늘 남는다.

    막아 두니 막다른 길이 생겼다 — 관리자가 **하나뿐인** 배포에서 그 사람의
    역할이 `hr` 로 박히면 「다른 관리자에게 요청」할 다른 관리자가 없다.
    HR 화면만 보며 갇힌다.

    ★ **등급은 여전히 자기 것을 못 바꾼다.** 그쪽은 내리면 진짜로 잠기고,
      되돌릴 사람이 자기뿐이면 셸로만 복구된다. 두 축은 위험이 다르다.
    """

    def test_tiers_with_a_role_slot_change_their_own(self):
        """
        ★ **최고관리자도 여기 들어왔다** (2026-11-02). 전에는 역할 칸이
        아예 없어(`assignable_roles` 가 빈 목록) 자기수정과 무관하게 막혔다.

        **시스템 관리자는 여전히 없다** — 업무를 보는 자리가 아니다.
        """
        for name, t in [("se-admin", Tier.ADMIN), ("se-dev", Tier.DEVELOPER),
                        ("se-sup", Tier.SUPER_ADMIN)]:
            person = who(name, t, role=UserProfile.Role.HR)
            self.client.force_authenticate(person)
            res = self.client.patch(
                f"/users/accounts/{person.pk}/role/",
                {"role": UserProfile.Role.REVIEWER}, format="json",
            )
            self.assertEqual(res.status_code, 200, f"{t}: {res.data}")

    def test_changing_your_own_role_leaves_no_audit_line(self):
        """
        ★ **자기 역할을 바꾼 것은 안 남긴다** (2026-11-02 결정).

        머리글의 역할 칸이 이 API 를 부른다 — 화면을 갈아 끼우려고 여러 번
        누르는 자리라, 남기면 「역할 부여」 줄이 처리 이력을 뒤덮어 **남의
        역할을 바꾼 진짜 기록이 묻힌다.**
        """
        person = who("se-noaudit", Tier.ADMIN, role=UserProfile.Role.HR)
        before = AuditEntry.objects.count()

        self.client.force_authenticate(person)
        res = self.client.patch(
            f"/users/accounts/{person.pk}/role/",
            {"role": UserProfile.Role.REVIEWER}, format="json",
        )

        self.assertEqual(res.status_code, 200, res.data)
        self.assertEqual(AuditEntry.objects.count(), before)

    def test_changing_someone_elses_role_still_leaves_one(self):
        """남을 세운 것은 남는다 — 「누가 누구를 세웠나」가 사라지면 안 된다"""
        boss = who("se-boss", Tier.SUPER_ADMIN)
        person = who("se-target", Tier.USER, role=UserProfile.Role.HR)
        before = AuditEntry.objects.count()

        self.client.force_authenticate(boss)
        res = self.client.patch(
            f"/users/accounts/{person.pk}/role/",
            {"role": UserProfile.Role.REVIEWER}, format="json",
        )

        self.assertEqual(res.status_code, 200, res.data)
        self.assertEqual(AuditEntry.objects.count(), before + 1)

    def test_the_only_admin_is_not_stuck(self):
        """
        ★ 이 시험이 푼 이유 그 자체다. 관리자가 하나뿐인데 역할이 `hr` 이면,
        전에는 그 사람이 HR 화면만 보며 갇혔다.
        """
        alone = who("se-alone", Tier.ADMIN, role=UserProfile.Role.HR)

        self.client.force_authenticate(alone)
        res = self.client.patch(
            f"/users/accounts/{alone.pk}/role/",
            {"role": UserProfile.Role.APPROVER}, format="json",
        )

        self.assertEqual(res.status_code, 200, res.data)
        alone.refresh_from_db()
        self.assertEqual(alone.profile.role, UserProfile.Role.APPROVER)

    def test_changing_your_role_does_not_lock_you_out(self):
        """
        바꾼 **뒤에도** 역할 부여 화면이 열려야 한다. 안 열리면 되돌릴
        길이 없고, 그게 원래 막아 뒀던 이유다.
        """
        person = who("se-back", Tier.ADMIN, role=UserProfile.Role.HR)
        self.client.force_authenticate(person)
        self.client.patch(
            f"/users/accounts/{person.pk}/role/",
            {"role": UserProfile.Role.SECURITY}, format="json",
        )

        back = self.client.patch(
            f"/users/accounts/{person.pk}/role/",
            {"role": UserProfile.Role.HR}, format="json",
        )

        self.assertEqual(back.status_code, 200, back.data)

    def test_a_plain_user_still_cannot(self):
        """등급이 `user` 면 자기 것이라도 못 바꾼다 — 세우는 일은 등급의 일이다"""
        person = who("se-plain", Tier.USER, role=UserProfile.Role.HR)

        self.client.force_authenticate(person)
        res = self.client.patch(
            f"/users/accounts/{person.pk}/role/",
            {"role": UserProfile.Role.REVIEWER}, format="json",
        )

        self.assertEqual(res.status_code, 403)

    def test_a_developer_still_cannot_change_their_own_tier(self):
        """역할은 화면이고 **권한은 자리다.** 자기 권한은 여전히 못 바꾼다"""
        dev = who("se-dev2", Tier.DEVELOPER)

        self.client.force_authenticate(dev)
        res = self.client.patch(
            f"/users/accounts/{dev.pk}/tier/", {"tier": Tier.USER}, format="json",
        )

        self.assertEqual(res.status_code, 403)


class RoleOrderTest(APITestCase):
    """
    **서버와 화면이 같은 차례를 들어야 한다.**

    화면은 이 목록 그대로 드롭다운을 그린다(`lib/roles.ts` 의 `assignableRoles`).
    한쪽만 바꾸면 두 목록이 갈리고, 어느 쪽이 맞는지 아무도 모른다.
    """

    def test_the_all_role_comes_first_for_a_developer(self):
        from users.roles import SEAT_ROLES, assignable_roles

        got = assignable_roles(Tier.DEVELOPER)

        self.assertEqual(got[0], UserProfile.Role.ALL)
        self.assertEqual(tuple(got[1:]), SEAT_ROLES)
