# backend-comp - 공용 백엔드 2차 생성(basis)

사내 업무 시스템이 같이 쓰는 Django 바닥 패키지 `basis` 와 그것을 돌려 보는 시연 프로젝트다. 같은 목적의 1차(`../backend`, P001 에서 추출)와 비교하려고 1차를 참고하지 않고 따로 설계했다. 생성 코드라 사람이 검토하고 테스트한 뒤에만 운영에 쓴다.

## 안에 있는 것

| 자리 | 하는 일 |
|---|---|
| `basis/commands.py` | 쓰기의 유일한 길. 명령 = 권한 → 입력 검증 → 실행 → 감사, 한 트랜잭션. `CrudCommands` 는 칸 목록을 반드시 받는다 |
| `basis/views.py` | 읽기 전용 뷰셋(정책 `scope` 필수, 모르는 검색 조건 400)과 명령 엔드포인트 |
| `basis/policy.py` | 정책 등록 · 판정 · 행 거르기, 등급 사다리, `can_manage` |
| `basis/models.py` | 생성 · 수정 기록, 버전, 소프트 삭제(`deleted_at`, 쿼리셋 delete 도 소프트), `alive_unique` |
| `basis/transitions.py` | 상태 전이 표 + 버전 검사 |
| `basis/crypto.py` | AES-256-GCM 암호화 칸, HMAC 검색 색인 칸, 형식별 마스킹 |
| `basis/audit/` | 추가만 되는 감사 기록 |
| `basis/accounts/` | 계정 모델 · 로그인 · 토큰 세대 · 로그아웃 · 비밀번호 정책 · 잠금 · 등급 · 역할 |
| `basis/attachments/` | 소유 대상에 묶인 첨부, 내용으로 형식 검사 |
| `basis/settings/base.py` | 프로젝트가 불러 쓰는 설정 기본값, `require_local_database` |
| `basis_example/`, `notes/` | 시연 프로젝트와 메모 앱(CRUD · 전이 · 첨부 · 암호화 칸 사용 예) |
| `tests/test_*.py` | 기능 테스트 |
| `tests/attack_test_001.py` | 001 리뷰에서 찾은 실패 유형 재현. 세 버전 비교 잣대 |
| `docs/` | 설계 · 구현 계획 |

## 어디서 시작하나

```
cd backend-comp
py -3.12 -m venv .venv
.venv/Scripts/python -m pip install -e ".[test]"
.venv/Scripts/python -m pytest -q
```

- 먼저 읽을 것: `docs/2026-12-14-design.md` §3(001 실패 유형 → 대응), §7(설계자 결정), §9(한계)
- 새 업무 앱 본보기: `notes/commands.py`(정책 등록 + 명령), `notes/urls.py`(엔드포인트)
- 프로젝트 설정 본보기: `basis_example/settings/test.py` - `BASIS` 에 `ROLES` · `ENCRYPTION_KEYS` · `ENCRYPTION_KEY_VERSION` · `INDEX_KEY` 를 환경 변수로 넣는다(키를 코드에 적지 않는다)
