"""
계정 삭제 — **잘못 발급한 계정을 치우는 자리다.**

퇴사·이직은 여기가 아니라 「잠금」이다(`AccountActiveView`). 지우는 것은
되돌릴 수 없고, 재입사하면 같은 계정을 다시 여는 것이 맞다. 여기는
「주소를 틀리게 적어 발급했다」처럼 **애초에 없었어야 할 계정**을 없앤다.

무엇이 따라 사라지고 무엇이 남나 — 세어서 확인한 것이다.

    사원(Employee)          **그대로 남는다.** User 와 FK 가 없다
    역할·연결(UserProfile)   같이 사라진다. 계정에 딸린 것이라 맞다
    처리 이력(AuditEntry)    **남는다.** `actor_name` 을 복사해 두기 때문이다
    `*_by` 정수 칸          FK 가 아니라 **DB 가 막아 주지 않는다**

마지막 것이 이 모듈이 있는 이유다. 지우면 그 칸이 허공을 가리킨다.
그래서 둘로 가른다 (2026-10-15 결정).

    결정 기록      누가 승인·검토·확정했나. **막는다** — 책임의 기록이다
    마지막 수정자   누가 마지막에 고쳤나. **끊고 지운다** — 같은 사실이
                   처리 이력에 행위자명까지 남아 있다

`last_login` 으로 가를 수 있을 것 같지만 **안 된다.** JWT 로그인은 그 칸을
적지 않아, 한 번도 안 찍힌 계정이 흔적 12건을 들고 있었다(실측 2026-10-15).
"""
from django.apps import apps
from django.db import transaction
from rest_framework import status
from rest_framework.exceptions import APIException, PermissionDenied

from users import tier


class AccountInUse(APIException):
    """한 일이 남아 있어 지울 수 없다. 틀린 요청(400)과 다르다"""
    status_code = status.HTTP_409_CONFLICT


#: 막는 칸. **손으로 적는다** — 자동으로 가르면 새로 생긴 결정 칸이 조용히
#: 「부수」로 분류되어 지워진다. 여기 없는 `*_by` 칸은 전부 부수로 보고 끊는데,
#: 그 목록이 바뀌면 `test_account_delete` 가 운다.
#
# 퇴사 검토·확정이 여기 없는 이유 — 2026-10-27 에 `employee` 칸을 지우고
# **발령**으로 옮겼다. 그래서 아래 `PersonnelOrder` 세 줄이 퇴사 결재까지
# 함께 덮는다. 칸이 줄었지 **막는 범위는 그대로**다.
DECISIONS: dict[tuple[str, str], str] = {
    ("hr.PersonnelOrder", "created_by"): "발령 기안",
    ("hr.PersonnelOrder", "reviewed_by"): "발령 검토",
    ("hr.PersonnelOrder", "approved_by"): "발령 승인",
    ("hr.RecruitmentCandidate", "reviewed_by"): "채용 검토",
    ("hr.RecruitmentCandidate", "confirmed_by"): "채용 확정",
}


def by_columns() -> list[tuple[type, str]]:
    """
    사용자 pk 를 **FK 가 아닌 정수로** 들고 있는 칸 전부.

    FK 였다면 `on_delete` 가 알아서 했을 일을 여기서 손으로 한다.
    """
    found = []
    for model in apps.get_models():
        for f in model._meta.fields:
            if f.name.endswith("_by") and f.get_internal_type() in (
                "IntegerField", "BigIntegerField",
            ):
                found.append((model, f.name))
    return found


def _rows(model):
    """**지운 행까지 본다.** 지운 발령도 되살릴 수 있고, 되살리면 승인자가 필요하다"""
    return (
        model.objects.all_with_deleted()
        if hasattr(model.objects, "all_with_deleted")
        else model.objects.all()
    )


def decisions_of(user) -> dict[str, int]:
    """이 계정이 내린 결정. 비어 있어야 지울 수 있다"""
    held: dict[str, int] = {}
    for model, field in by_columns():
        label = DECISIONS.get((model._meta.label, field))
        if label is None:
            continue
        count = _rows(model).filter(**{field: user.pk}).count()
        if count:
            held[label] = held.get(label, 0) + count
    return held


def incidental_columns() -> list[tuple[type, str]]:
    """결정이 아닌 `*_by` 칸 — 끊고 지운다"""
    return [(m, f) for m, f in by_columns() if (m._meta.label, f) not in DECISIONS]


@transaction.atomic
def delete_account(actor, target) -> int:
    """
    계정을 지운다. **끊은 칸 수**를 돌려준다.

    **시스템 관리자만** 막는다. 전에는 전체 권한(admin 이상) 전부를 막았는데,
    그러면 잘못 발급한 관리자 계정을 치우는 데 등급 내리기가 한 단계 더 붙는다.
    실제로 지키는 것은 다른 셋이다 — 자기 계정 · 윗등급 · 결정 기록
    (2026-10-16 · 잠그기와 같은 결).
    """
    if actor.pk == target.pk:
        raise PermissionDenied("자기 계정은 지울 수 없습니다. 다른 관리자에게 요청해 주세요.")
    tier.require_can_manage(actor, target)
    if tier.is_master(target):
        raise PermissionDenied("시스템 관리자 계정은 지울 수 없습니다.")

    held = decisions_of(target)
    if held:
        said = " · ".join(f"{label} {n}건" for label, n in held.items())
        raise AccountInUse(
            f"이 계정이 결정한 기록이 있어 지울 수 없습니다 — {said}. "
            "지우면 누가 결정했는지 알 수 없게 됩니다. 대신 계정을 잠가 주세요.",
        )

    cleared = 0
    for model, field in incidental_columns():
        cleared += _rows(model).filter(**{field: target.pk}).update(**{field: None})
    target.delete()
    return cleared
