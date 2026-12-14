import pytest
from django.contrib.auth.models import AnonymousUser
from django.core.exceptions import ImproperlyConfigured

from basis import clock
from basis.errors import Denied
from notes.models import Note

pytestmark = pytest.mark.django_db


def test_unregistered_action_denied(isolated_policies, make_user):
    with pytest.raises(Denied):
        isolated_policies.check(make_user(roles=["writer"]), "nobody.registered")


def test_anonymous_denied(isolated_policies):
    isolated_policies.register("t.read", roles=("writer",))
    with pytest.raises(Denied):
        isolated_policies.check(AnonymousUser(), "t.read")


def test_role_required(isolated_policies, make_user):
    isolated_policies.register("t.write", roles=("writer",))
    isolated_policies.check(make_user("w", roles=["writer"]), "t.write")
    with pytest.raises(Denied):
        isolated_policies.check(make_user("r", roles=["reviewer"]), "t.write")


def test_superuser_gets_no_bypass(isolated_policies, make_user):
    isolated_policies.register("t.write", roles=("writer",))
    with pytest.raises(Denied):
        isolated_policies.check(make_user("s", is_superuser=True), "t.write")


def test_register_requires_roles_or_tiers(isolated_policies):
    with pytest.raises(ImproperlyConfigured):
        isolated_policies.register("t.open")


def test_unknown_role_rejected_at_register(isolated_policies):
    with pytest.raises(ImproperlyConfigured):
        isolated_policies.register("t.x", roles=("ghost",))


def test_system_tier_cannot_do_business(isolated_policies, make_user):
    isolated_policies.register("t.write", roles=("writer",))
    with pytest.raises(Denied):
        isolated_policies.check(make_user("sys", tier="system", roles=["writer"]), "t.write")


def test_system_tier_can_do_non_business(isolated_policies, make_user):
    isolated_policies.register("t.grant", tiers=("system",), business=False)
    isolated_policies.check(make_user("sys", tier="system"), "t.grant")


def test_object_check_applied(isolated_policies, make_user):
    isolated_policies.register("t.edit", roles=("writer",), object_check=lambda actor, target: target.title == actor.username)
    actor = make_user("mine", roles=["writer"])
    isolated_policies.check(actor, "t.edit", Note(title="mine"))
    with pytest.raises(Denied):
        isolated_policies.check(actor, "t.edit", Note(title="other"))


def test_can_manage_requires_strictly_higher(make_user):
    from basis.policy import can_manage

    owner = make_user("o", tier="owner")
    admin = make_user("a", tier="admin")
    admin2 = make_user("a2", tier="admin")
    system = make_user("s", tier="system")
    assert can_manage(owner, admin)
    assert not can_manage(admin, admin2)
    assert not can_manage(owner, owner)
    assert not can_manage(owner, system)
    assert not can_manage(admin, owner)


def test_scope_filters_rows(isolated_policies, make_user):
    isolated_policies.register("t.list", roles=("writer",), scope=lambda actor, qs: qs.filter(title=actor.username))
    Note.objects.create(title="w")
    Note.objects.create(title="x")
    rows = isolated_policies.scope(make_user("w", roles=["writer"]), "t.list", Note.objects.all())
    assert [n.title for n in rows] == ["w"]


def test_scope_unregistered_denied(isolated_policies, make_user):
    with pytest.raises(Denied):
        isolated_policies.scope(make_user(roles=["writer"]), "t.none", Note.objects.all())


def test_temp_password_blocks_everything(isolated_policies, make_user):
    isolated_policies.register("t.write", roles=("writer",))
    isolated_policies.register("t.change_pw", tiers=("member", "admin", "owner", "system"), business=False, password_exempt=True)
    user = make_user("w", roles=["writer"], temp_password_until=clock.now())
    with pytest.raises(Denied) as caught:
        isolated_policies.check(user, "t.write")
    assert caught.value.code == "password_change_required"
    isolated_policies.check(user, "t.change_pw")
