# backend - INTERX 공용 백엔드(workbase)

이름: 바닥 패키지는 `workbase`(업무 시스템의 바닥, 기획안 1 · 2장의 공통 플랫폼), 그 위의 ITSM 앱은 `ticketing`(티켓 발급 · 세트 · 단계 · 카드 · 룰, 아직 없음).

P001 HR-EMS 백엔드에서 업무와 무관한 바닥(코어 · 계정 · 감사 기록 · 첨부)을 떼어 낸 Django 패키지다. P018 ITSM 이 이 위에서 만들어지고, 다른 사내 시스템도 같은 패키지를 설치해 쓰는 것이 목표다. 생성 코드라 사람이 검토하고 테스트한 뒤 운영에 반영한다.

## 안에 있는 것

- `workbase/core` - 소프트 삭제 모델 · 매니저, 기본 시리얼라이저, 공용 뷰셋(엄격한 검색 조건 · 페이지 · 상세 전환), 기본이 닫힌 역할 권한(`HasRole`), 계정 상태 미들웨어, 응답 형식, 조사(`josa`)
- `workbase/accounts` - 계정 프로필 · 등급(tier) · 역할 판정, 계정 발급 · 임시 비밀번호, 로그인(JWT), 비밀번호 변경 · 재발급, 잠금 · 삭제
- `workbase/audit` - 감사 기록(`AuditEntry`)과 기록 함수 하나. 고치기 · 지우기를 모델과 쿼리셋 양쪽에서 막는다
- `workbase/attachments` - 첨부 업로드 규칙 · 서명 URL · 파기
- `workbase/settings_base.py` - 각 프로젝트가 불러 쓰는 설정 기본값
- `workbase/conf.py` - 프로젝트가 `WORKBASE` 설정으로 바꾸는 값(역할 목록 · 결정 칸 · 업로드 자리 등)
- `testproject/` - 패키지를 돌려 보는 최소 프로젝트. `sample` 앱의 `Note` 는 공용 뷰셋 시험용이다

## 어디서 시작하나

```
cd backend
python -m venv .venv
.venv/Scripts/python -m pip install -e .
.venv/Scripts/python manage.py test workbase
```

새 프로젝트는 `testproject/settings.py` 를 본보기로 `from workbase.settings_base import *` 한 뒤 `INSTALLED_APPS` 에 `WORKBASE_APPS`, `MIDDLEWARE` 맨 끝(인증 미들웨어 뒤)에 `WORKBASE_MIDDLEWARE`, 그리고 `WORKBASE["ROLES"]` 를 적는다. 운영 보안 설정은 `production_security(env)` 결과를 `globals().update()` 로 넣는다.

## P001 에서 바꾼 것

업무와 엮인 곳을 끊었다.

| P001 | 여기 | 이유 |
|---|---|---|
| 역할 다섯이 코드에 박힘(hr · rev · apr · sec · ga) | `WORKBASE["ROLES"]` 로 받음, 뷰는 `ANY_ROLE` | 시스템마다 역할이 다르다(ITSM 은 요청자 · 담당자 · 운영자) |
| `UserProfile.employee` 가 `hr.Employee` 를 가리킴 | `display_name` 칸 + `ACTOR_NAME_RESOLVER` 설정 | 인사 표가 없는 시스템도 쓴다. P001 은 해석 함수로 직원 실명을 꽂는다 |
| 감사 기록의 대상이 `employee` 하나 | `target_type` + `target_id` | 티켓 · 계정 등 무엇이든 대상이 된다 |
| 공용 뷰셋이 `hr.services.delete_audit` 를 부름 | `audit.service.record_delete` | 바닥이 업무 앱을 부르면 층이 뒤집힌다 |
| 결정 칸 목록이 HR 모델로 박힘 | `WORKBASE["DECISION_COLUMNS"]` | 시스템마다 결정 기록이 다르다 |
| 첨부 자리가 후보자 · 직원 · 포털 링크 | 업로드 종류(`UPLOAD_FOLDERS`) + 올린 계정 | 포털은 HR 전용이라 뺐다 |
| 쓰지 않던 시리얼라이저 넷, `AnnotatedDateField` | 뺌 | 쓰는 곳이 없거나 HR 전용 |

## 같이 고친 보안 문제 (P001 검토 2026-12-14)

| 문제 | 고친 것 | 확인한 테스트 |
|---|---|---|
| 비밀번호 재발급이 대상 등급을 안 봐 윗등급 · 같은 등급 계정을 넘겨받을 수 있음 | 같거나 높은 등급은 재발급 거부 | `test_password.PasswordResetTests` |
| 잠금 · 삭제 · 실명(직원 연결) 변경에 윗등급 검사 없음 | 셋 다 윗등급 거부 | `test_account_admin.AccountGuardTests` |
| `NUM_PROXIES` 가 DRF 설정 밖에 있어 횟수 제한을 헤더로 우회 | `REST_FRAMEWORK` 안으로 | `test_text_and_settings` |
| 지운 행을 `PATCH ?soft_delete_mode=all {"is_deleted": false}` 로 되살림 | `is_deleted` 는 늘 읽기 전용 | `test_viewset` |
| 삭제분 조회가 조회 역할 전원에게 열림 | 관리자 이상만(`can_view_deleted` 로 바꿀 수 있음) | `test_viewset` |
| 쿼리셋 `.delete()` 가 실제 삭제와 CASCADE | 소프트 삭제로, 실제 삭제는 `hard_delete()` | `test_soft_delete` |
| 임시 비밀번호를 서버가 강제하지 않음 | 미들웨어가 비밀번호 변경 · 내 정보 · 로그인 말고는 막음 | `test_middleware` |
| 비밀번호를 바꾸거나 재발급 · 잠금해도 기존 토큰이 최대 7일 살아 있음 | 토큰에 자격증명 버전(`cv`)을 싣고 바뀌면 거부, refresh 토큰 블랙리스트 | `test_password`, `test_account_admin` |
| 마지막 시스템 관리자 판정이 `createsuperuser` 계정을 못 셈 | Django 플래그까지 셈 | `test_account_admin.TierAssignTests` |
| 첨부 파기가 트랜잭션 안에서 저장소를 지워 롤백되면 파일만 사라짐 | 커밋 뒤에 지움, 실패는 로그 | `test_attachments.DiscardTests` |
| 저장소 삭제 실패를 `except: pass` 로 삼킴 | 로그로 남김 | - |
| 감사 기록을 고치거나 지울 수 있음 | 모델 · 쿼리셋 · admin 에서 막음 | `test_audit` |
| API 문서가 로그인 없이 열림 | `SERVE_PERMISSIONS` 로그인 필요 | `test_text_and_settings` |
| 비밀번호 최소 8자 | 12자(사내 기준) | - |

고친 곳 7개는 일부러 되돌려 테스트가 실패하는지 확인했다(2026-12-14).

## 아직 안 한 것

- P001 을 이 패키지로 갈아 끼우지 않았다. 앱 이름(`users` → `accounts`), 감사 표 칸(`employee` → `target_*`), 첨부 칸(`uploaded_by_link`)이 달라 운영 DB 이관 마이그레이션이 필요하다. 운영 중인 시스템이라 담당자 결정과 배포 일정이 먼저다.
- 운영 DB(PostgreSQL)로 테스트를 돌리지 않았다. 지금은 SQLite 메모리 DB 다.
- nginx 가 `X-Forwarded-For` 를 덮어쓰는지 확인해야 `NUM_PROXIES` 가 제대로 동작한다.
- 결재 전이 잠금(`select_for_update`)은 업무 서비스의 일이라 패키지에 없다. ITSM 세트 · 단계 엔진에서 처음부터 넣는다.
