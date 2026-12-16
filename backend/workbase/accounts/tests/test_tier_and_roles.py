from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings

from workbase.accounts import tier as tier_svc
from workbase.accounts.models import UserProfile
from workbase.accounts.roles import (
    RoleMissing,
    actor_name_of,
    actor_role_of,
    assignable_roles,
    grantable_roles,
    has_role,
)
from workbase.core.tests.helpers import make_user

Tier = UserProfile.Tier
User = get_user_model()


def name_from_directory(user):
    return f"{user.username}-실명"


class TierTests(TestCase):
    def test_set_tier_keeps_django_flags_in_step(self):
        user = make_user("u")
        tier_svc.set_tier(user, Tier.SYSTEM_ADMIN)
        self.assertTrue(user.is_superuser and user.is_staff)
        tier_svc.set_tier(user, Tier.SUPER_ADMIN)
        user.refresh_from_db()
        self.assertFalse(user.is_superuser or user.is_staff)

    def test_createsuperuser_account_reads_as_system_admin(self):
        root = User.objects.create_superuser("root", password="x")
        self.assertEqual(tier_svc.tier_of(root), Tier.SYSTEM_ADMIN)
        self.assertEqual(tier_svc.system_admin_count(), 1)

    def test_grants_only_lower_tiers(self):
        boss = make_user("boss", tier=Tier.SUPER_ADMIN)
        self.assertEqual(set(tier_svc.grantable_tiers(boss)), {Tier.USER, Tier.ADMIN})
        self.assertEqual(tier_svc.grantable_tiers(make_user("plain")), ())


class RoleTests(TestCase):
    def test_full_power_holds_every_role(self):
        admin = make_user("a", tier=Tier.ADMIN)
        self.assertTrue(has_role(admin, ("agent",)))
        self.assertEqual(grantable_roles(admin), ("requester", "agent", "operator"))

    def test_plain_user_holds_only_own_role(self):
        agent = make_user("g", role="agent")
        self.assertTrue(has_role(agent, ("agent",)))
        self.assertFalse(has_role(agent, ("operator",)))
        self.assertEqual(grantable_roles(agent), ())

    def test_system_admin_takes_no_role(self):
        self.assertEqual(assignable_roles(Tier.SYSTEM_ADMIN), ())

    def test_actor_role_requires_role_for_decisions(self):
        with self.assertRaises(RoleMissing):
            actor_role_of(make_user("n"))
        self.assertEqual(actor_role_of(make_user("m"), default="self"), "self")

    def test_actor_name_prefers_display_name_then_resolver(self):
        user = make_user("kim", display_name="김철수")
        self.assertEqual(actor_name_of(user), "김철수")
        with override_settings(WORKBASE={
            "ROLES": (("agent", "담당자"),),
            "ACTOR_NAME_RESOLVER": "workbase.accounts.tests.test_tier_and_roles.name_from_directory",
        }):
            self.assertEqual(actor_name_of(user), "kim-실명")
