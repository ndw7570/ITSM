# backend-java 이식 작업표

backend-fin(Django 공용 틀)의 정책을 그대로 Java 로 새로 만든다. 기준 문서는 backend-fin 의 `docs/frame-intent.md` · `docs/frame-spec.md` · `docs/frame-gaps.md` 다.

## 진행

| 단계 | 할 일 | 끝 기준 | 상태 |
|---|---|---|---|
| 0 | 결정: 실행 환경 · DB 접근 · 빌드 도구 · backend-fin 커밋 | 답 받음 | 완료(커밋은 요청 시) |
| 1 | 버전 확인 | 아래 버전표 | 완료 |
| 2 | 대응표: 검사 항목 55개마다 Django 방식 → Java 방식, 대체 · 제외 표시 | `docs/frame-spec.md` + 대응표 | 완료(결정 J-1 ~ J-5 확정) |
| 3 | 뼈대: 프로젝트 · 설정 분리(운영/테스트) · 응답 봉투 · 에러 코드표 · 공통 예외 처리 | 빌드 · 첫 테스트 통과 | 완료(테스트 20 통과) |
| 4 | 영역별 이식 K → C → D → F → E → G (테스트 먼저 옮기고 구현) | 영역마다 테스트 통과 | 완료(2026-12-16). 테스트 236(1건은 PostgreSQL 에서만). 되돌림 점검 K·C·D 18 · F 25 · E 19 · G 8 건 모두 실패 확인 |
| 5 | 규칙 검사기: `rules/` → ArchUnit(구조 검사 도구) | 위반 0 | 완료(2026-12-16). `src/test/java/com/interxlab/frame/rules/` 규칙 DEP-1~4 · LAY-1~5 · VIEW-1 · 3 · 4 · RES-1 · CODE-1 · 2, 실제 코드 위반 0, 심어 둔 위반은 모두 잡음. 전체 테스트 254 |
| 6 | 관문 G-1 ~ G-5: PostgreSQL 전체 · 되돌림 점검 · 독립 리뷰 | 고위험 0 | 대기 |

## 빌드 · 테스트 명령

```
docker run --rm -m 2g -e MAVEN_OPTS="-Xmx768m" -v "<P018-itsm 절대경로>:/p018" -v frame-m2:/root/.m2 -w /p018/development/source/ITSM/backend-java maven:3.9-eclipse-temurin-17 mvn -B -ntp test
```

- 프로젝트 루트(P018-itsm)를 올리는 까닭: `SourceMapTest` 가 프로젝트 `TOC.md` 를 읽는다.

- Git Bash 에서는 앞에 `MSYS_NO_PATHCONV=1` 을 붙인다.
- 빼는 라이브러리: 전자정부 모듈이 딸려 오는 MySQL 드라이버(GPLv2 계열) · MyBatis · iBatis · protobuf · log4j 구현체. `dependency:list` 에 0건이어야 한다.

## 결정 (2026-12-16, 사용자)

- 실행 환경: PC 에 JDK 를 설치하지 않고 Docker 안에서 빌드 · 테스트한다.
- DB 접근: JPA(Hibernate, ORM). MyBatis(직접 SQL)는 쓰지 않는다.
- 빌드 도구: Maven.
- backend-fin 커밋: 사용자가 요청할 때 한다.

## 버전표 (2026-12-16 확인)

| 항목 | 값 | 근거 |
|---|---|---|
| 전자정부 표준프레임워크 | 5.0.2 FINAL (2026-09-22) | GitHub `eGovFramework/egovframe-runtime` 릴리스. 5.1.0 은 Beta 라 쓰지 않음 |
| 라이선스 | Apache-2.0 | GitHub 저장소 라이선스 |
| Java | 17 | 5.0.2 루트 pom `java.version` |
| Spring Framework | 6.2.11 | 5.0.2 루트 pom |
| Spring Boot | 3.5.6 | 5.0.0 릴리스 노트(5.0.1 · 5.0.2 노트에는 판 표시 없음) |
| Hibernate | 6.6.12.Final | 5.0.2 `psl-data-jpa` pom |
| Hibernate(실제 빌드) | 6.6.29.Final | Spring Boot 3.5.6 의존 관리가 같은 6.6 줄의 새 패치로 올림. 2026-12-16 `dependency:list` 확인 |
| 산출물 저장소 | `https://maven.egovframe.go.kr/maven/` (artifactId `egovframe-rte-*`) | 5.0.2 pom 내려받기 확인. Maven Central 에는 없음 |

- 주의: Spring Boot 3.5 의 공개 지원은 2026-06-30 에 끝났다(2차 자료). 전자정부 프레임워크는 보안 수정을 자체 판(`-egov` 접미사)으로 내고 있다. 대상 기관의 요구 판은 실제 제안요청서로 다시 확인한다.

## 이식 메모 (Django 와 다르게 한 곳)

| 자리 | Django | Java | 이유 |
|---|---|---|---|
| 모르는 `soft_delete_mode` 값 | 조용히 기본 모드 | 400 `INVALID_FILTER_VALUE` | 원칙 3(조용히 실패하지 않는다) |
| 지운 행 숨기기 | 기본 매니저 | Hibernate 필터 `alive`(모든 세션에 기본으로 켬). `em.find` 는 필터를 안 거치므로 공용 저장소의 `findById` 가 지운 행을 뺀다 | 지운 부모를 가리키는 자식은 부모를 그대로 읽어야 해서(Django 의 정방향 참조와 같음) 키 조회에는 필터를 걸지 않는다 |
| 삭제 가로채기 | 모델 · 쿼리셋 `delete()` | Hibernate 삭제 이벤트 교체. `repository.delete` · `em.remove` · 이름으로 만든 삭제 메서드가 모두 소프트 삭제 | JPQL 대량 삭제(`delete from`)는 이벤트를 안 거친다. 5단계 ArchUnit 규칙으로 막는다 |
| 부모 · 자식 규칙 | `on_delete` | `@ParentRule(CASCADE · PROTECT · NONE)`. 소프트 삭제 부모를 가리키는 연결에 없으면 서버가 안 뜬다 | 원칙 2(닫힌 기본값) |
| 감사 기록 수정 금지 | 모델 · 쿼리셋 · 기본 관리자 | `@PreUpdate` · `@PreRemove` 예외 + 저장소에 삭제 · 수정 메서드 없음 + PostgreSQL 트리거(`db/vendor/postgresql`) | 칸에 `updatable=false` 를 달면 Hibernate 가 수정을 조용히 버려서 쓰지 않는다 |
| 쓰기 요청 트랜잭션 | `ATOMIC_REQUESTS` | 서블릿 필터. 응답을 버퍼에 담고, 확정(commit)한 뒤에 내보낸다. 4xx · 5xx 면 되돌림 | 확정이 실패했는데 200 이 먼저 나가는 일을 막는다 |
| 바뀌지 않은 부모 연결 재확인 생략 | 같음 | 같음 | 성능 장치라 동작 테스트가 없다(되돌려도 테스트 통과) |
| 계정 잠금 | 잠그면 지금 토큰만 막힘. 다시 열면 옛 토큰이 다시 통함 | 잠글 때 토큰 판 번호를 올려, 다시 열어도 옛 토큰은 거부 | 스펙 F-F3 「잠금은 기존 토큰을 끊는다」 |
| 마지막 시스템 관리자 | `is_superuser` 플래그 계정도 셈 | 등급만 셈. 시스템 관리자 행 전부를 번호 순으로 잠근 뒤 셈 | 플래그가 없음. 서로 강등하는 동시 요청이 교착되지 않게 |
| 갱신 토큰 폐기 | simplejwt 블랙리스트 | `revoked_tokens` 표(jti). 만료된 줄 청소는 아직 없음 | 같은 동작 |
| 비밀번호 규칙 | Django 검사기 4개(흔한 비밀번호 목록 포함) | 12자 이상 · 숫자만 금지 · 영문 · 숫자 · 기호 중 두 가지 이상 · 로그인 ID 포함 금지. 흔한 비밀번호 목록은 없음 | 회사 기준(12자 이상, 섞기) |
| 없는 계정으로 로그인 | 상관 안 함 | 없는 계정도 비밀번호 비교를 한 번 해 응답 시간을 맞춤 | 계정이 있는지 응답 시간으로 드러나지 않게 |
| 주소 끝 `/` | `/users/me/` | `/users/me` | Spring 기본 |
| 로그인 횟수 제한(분당 5회) | 있음 | G 영역에서 | 429 장치와 같이 만든다 |
| 업무 엔드포인트를 GET 만 둔 경우 POST | 403(역할 표에 없음) | 405 | 요청 방식 판단이 역할 판단보다 먼저 |
| 쓰기 응답 | 쓰기용 시리얼라이저 모양 | 상세 모양 | 화면이 다시 읽지 않아도 되게 |
| `ordering` · `cursor` 파라미터 | 받고 무시 | 400 | 원칙 3(조용히 실패하지 않는다) |
| `page_size` 잘못된 값 | 무시하고 기본값 | 400. 최대값(200) 넘으면 200 으로 | 원칙 3 |
| 목록에 딸린 하위 목록(1:N) | 기본 매니저가 지운 행을 뺌 | 엔티티 필터가 1:N 목록에는 안 걸려서, 소프트 삭제 행을 모으는 목록에 `@Filter(alive)` 가 없으면 서버가 안 뜸 | E 영역에서 찾은 결함. 원칙 2(닫힌 기본값) |
| 역할 표 | 뷰마다 `{"list": ..., "*": ...}` | `@ActionRoles(actions, roles)` + 클래스 `@AllowedRoles`(나머지). 「설정에 있는 아무 역할」 은 `AllowedRoles.ANY_ROLE` | 같은 동작 |
| 실행 중 역할 목록 바꾸기 테스트 | `override_settings` | 없음 | 설정 객체가 고정. 요청마다 설정 객체에서 읽는 것은 같음 |
| 횟수 제한 저장 자리 | Django 캐시(기본은 프로세스 메모리) | 프로세스 메모리(밀어내는 창, `RateLimiter`). 서버를 여러 대 띄우면 대마다 따로 센다 | 외부 의존성(Redis · Bucket4j)을 아직 들이지 않음. 여러 대 운영 때 다시 정한다 |
| 로그인 횟수 제한 | 로그인한 채로 부르면 세지 않음(익명 제한 상속) | 토큰이 있어도 주소로 센다 | 더 엄격한 쪽 |
| 테스트 설정의 제한 값 | 운영 값 그대로(테스트마다 캐시 비움) | 테스트 프로필은 크게 풀고, 제한 테스트만 낮은 값으로 따로 띄움 | 테스트끼리 횟수를 나눠 쓰지 않게 |
| 규칙 파일 | `rules/frame-rules.toml` + `rules/check.py` | ArchUnit 테스트 `rules/FrameRules`(규칙 값은 상수) + `FrameRulesTest`. 규칙 이름(DEP · LAY · VIEW · RES · CODE)을 그대로 씀 | 결정 J-3 · F-J1 |
| core → users 입구 | 파일 3개(감사 · 권한 · 시스템 관리자 미들웨어) | 클래스 2개(`CurrentUser` · `Tier`)만 | Java 는 현재 사용자 객체를 여러 자리에서 읽는다. 입구를 클래스로 좁힘 |
| 틀 → config | 금지(`django.conf.settings` 로 읽음) | 설정값 객체 `FrameProperties` 하나만 허용 | settings 에 해당하는 것이 그 객체 |
| VIEW-2(필터 방식 하나) | 있음 | 해당 없음 | Java 는 필터 선언 방식이 하나뿐 |
| 파일 이름 소문자(LAY-4) | .py · .md · .toml | .md · .yml · .yaml · .properties · .toml. `.java` 는 클래스 이름 규칙, Flyway `.sql` 은 `V` 대문자 규칙 때문에 뺌 | 언어 · 도구 규칙 |
| 새 규칙 | - | DEP-4(도메인 예시는 운영 코드에 없음, F-A3) · LAY-2(엔티티 · 컨트롤러 · 저장소 · 서비스 자리) · LAY-5(@Configuration 은 config, F-B3) · CODE-2(대량 쓰기 금지, D 이식 메모) | Java 에서 새로 생긴 빈틈 |
