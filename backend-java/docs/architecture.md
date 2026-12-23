# backend-java 아키텍처 지도

AI · 사람이 이 저장소에서 가장 먼저 읽는 문서다. 패키지 지도, 의존 방향, 흐름(DSL)을 쥔다. 파일 하나하나의 설명은 `docs/code/` 아래 소스와 같은 경로의 짝 .md 에 있다.

- 짝 .md 규칙: `src/main/java/com/interxlab/frame/<경로>/<이름>.java` 의 설명은 `docs/code/<경로>/<이름 소문자>.md`.
- 검사: [SourceMapTest](../src/test/java/com/interxlab/frame/rules/SourceMapTest.java) 가 짝 · 기계 칸 · 링크 · 흐름 · TOC 를 대조한다. 구조 규칙은 [FrameRules](../src/test/java/com/interxlab/frame/rules/FrameRules.java).
- 문법 풀이: [java-syntax.md](java-syntax.md). 짝 .md 마다 「이 파일의 문법」 줄로 그 파일에 나오는 문법 칸을 건다.
- 지금 짝 .md 를 둔 범위: `core/web`(시범). 나머지 패키지는 2단계에서 채운다.

## 패키지 지도

| 패키지 | 하는 일 | 짝 .md |
|---|---|---|
| `config` | 설정값 객체(`FrameProperties`) · 보안 · JPA · 인터셉터 등록 | 2단계 |
| `core/error` | 에러 코드표 · 예외 형식 | 2단계 |
| `core/web` | 요청 번호 · 프록시 헤더 · 쓰기 트랜잭션 · 응답 봉투 · 오류 응답 · 공용 CRUD 컨트롤러 | [core/web](code/core/web/crudcontroller.md) 외 12개 |
| `core/security` | 공개 · 역할 판단 · 횟수 제한 | 2단계 |
| `core/entity` | 소프트 삭제 · 부모 자식 규칙 · 공용 저장소 | 2단계 |
| `core/audit` | 감사 기록(고칠 수 없음) | 2단계 |
| `core/text` | 이름 바꾸기 · 조사 | 2단계 |
| `users/*` | 계정 · 등급 · 로그인 · 토큰 · 임시 비밀번호 | 2단계 |

의존 방향: 도메인 → `users` → `core`. `core` 는 `users` 의 `CurrentUser` · `Tier` 만 쓴다. 틀은 `config` 중 `FrameProperties` 만 읽는다(규칙 DEP-1 ~ DEP-4).

## 흐름

단계 한 줄은 `- 클래스.메서드  설명` 이다. 검사가 클래스 · 메서드가 실제로 있는지 본다.

### request

요청 한 건이 들어와서 응답이 나가기까지.

```flow
flow: request
entry: 모든 HTTP 요청
steps:
  - RequestIdFilter.doFilterInternal         요청 번호를 정하고 응답 머리에 단다
  - ProxyHeaders.doFilterInternal            프록시 단수만큼 손님 주소 · HTTPS 를 바로잡는다
  - AccountJwtConverter.convert              토큰 확인 · 계정 다시 읽기 · 임시 비밀번호 만료(Spring Security 안)
  - WriteTransactionFilter.doFilterInternal  GET 외에는 트랜잭션, 4xx · 5xx 면 되돌림, 확정 뒤에 응답을 내보냄
  - SystemAdminReadOnly.preHandle            시스템 관리자의 업무 쓰기 차단
  - TempPasswordGate.preHandle               임시 비밀번호면 변경 전까지 차단
  - RoleGuard.preHandle                      선언된 역할 표로 판단(없으면 차단)
  - RateLimitGate.preHandle                  횟수 제한
  - EnvelopeAdvice.beforeBodyWrite           성공 응답을 봉투로 감싼다
  - FrameExceptionHandler.handle             예외를 에러 코드로 바꾼다
  - ErrorWriter.write                        실패 응답을 JSON 으로 쓴다
```

검증: [ResponseShapeTest](../src/test/java/com/interxlab/frame/core/web/ResponseShapeTest.java) · [WriteTransactionTest](../src/test/java/com/interxlab/frame/core/web/WriteTransactionTest.java) · [ProxyHeadersTest](../src/test/java/com/interxlab/frame/core/web/ProxyHeadersTest.java) · [ClosedByDefaultTest](../src/test/java/com/interxlab/frame/core/security/ClosedByDefaultTest.java) · [RateLimitTest](../src/test/java/com/interxlab/frame/core/security/RateLimitTest.java)

### list

공용 컨트롤러의 목록 조회.

```flow
flow: list
entry: GET /api/{도메인}
steps:
  - CrudController.list       파라미터를 읽고 페이지 · 선택 목록 · 상세 여부를 고른다
  - CrudController.readMode   삭제 모드는 관리자 이상만(아니면 403)
  - CrudController.rowsFor    모르는 조건 400, 선언한 조건 · 삭제 모드 · 선언한 기본 조건을 합친다
  - SoftDeletes.inMode        all · deleted 모드면 지운 행 숨김 필터를 잠시 끈다
  - CrudQueries.count         전체 건수
  - CrudQueries.rows          번호를 먼저 고르고, 행은 엔티티 그래프로 한 번에 읽는다
  - CrudController.render     all 모드일 때만 is_deleted 를 보인다
```

검증: [SampleListTest](../src/test/java/com/interxlab/frame/sample/SampleListTest.java) · [SampleDeleteModeTest](../src/test/java/com/interxlab/frame/sample/SampleDeleteModeTest.java) · [UnpagedCapTest](../src/test/java/com/interxlab/frame/sample/UnpagedCapTest.java)

### delete

공용 컨트롤러의 삭제. 행은 지우지 않고 삭제 표시만 한다.

```flow
flow: delete
entry: DELETE /api/{도메인}/{id}
steps:
  - CrudController.destroy         삭제 요청을 받는다
  - CrudController.lockForWrite    먼저 행을 잠근다. 지운 행이면 404
  - FrameRepositoryImpl.lockById   조인 없는 select ... for update
  - Removals.remove                삭제와 감사 기록을 한 트랜잭션으로
  - SoftDeleteListener.onDelete    삭제 표시. CASCADE 는 하위도 같이, PROTECT 면 409
  - Audit.record                   감사 기록(고칠 수 없음)
  - EnvelopeAdvice.envelope        {id} 와 메시지를 봉투로
```

검증: [SampleWriteTest](../src/test/java/com/interxlab/frame/sample/SampleWriteTest.java) · [SoftDeleteTest](../src/test/java/com/interxlab/frame/core/entity/SoftDeleteTest.java) · [AuditTest](../src/test/java/com/interxlab/frame/core/audit/AuditTest.java) · [RowLockTest](../src/test/java/com/interxlab/frame/sample/RowLockTest.java)
