# FilterField

원본: [FilterField.java](../../../../src/main/java/com/interxlab/frame/core/web/FilterField.java) · 지도: [architecture.md](../../../architecture.md)

이 파일의 문법: [record](../../../java-syntax.md#record) · [enum](../../../java-syntax.md#enum) · [static](../../../java-syntax.md#static)

## 한눈에

목록 주소 뒤에 붙는 검색어 하나가 "어느 칸을, 어떻게 찾을지" 정하는 약속표다. 여기 적지 않은 검색어는 받지 않는다.

```text
  주소 뒤 검색어                       FilterField 선언                    실제로 찾는 것
  ─────────────────────────────────    ─────────────────────────────────   ─────────────────────────
  ?title=모니터                    →   contains("title")               →   제목에 "모니터"가 들어감 (대소문자 무시)
  ?category=3                      →   equalsTo("category.id")         →   분류 번호가 3
  ?status=OPEN&status=DONE         →   in("status")                    →   상태가 OPEN 또는 DONE
  ?unapproved=true                 →   isNull("approvedBy")            →   승인한 사람이 비어 있음
```

- 왼쪽 이름(`title`, `category` 등)은 업무 컨트롤러가 정한다. 실제 칸 이름과 달라도 된다.
- `contains` · `equalsTo` 는 값이 비어 있으면(`?title=`) 그 조건을 건너뛴다.
- `isNull` 은 `true` 면 "비어 있음", 그 밖의 값이면 "채워져 있음"을 찾는다.
- 예시는 샘플 물품 [ItemController](../../../../src/test/java/com/interxlab/frame/sample/web/ItemController.java) 의 선언이다.

## 사람 칸

- 역할: 검색 조건 선언 한 칸(칸 경로 + 연산 `EQUALS` · `CONTAINS` · `IN` · `IS_NULL`).
- 쓰는 곳: [crudcontroller.md](crudcontroller.md) 의 `filterFields()`. 예: `FilterField.contains("title")`, `FilterField.equalsTo("category.id")`.

## 기계 칸

공개 메서드:

- `FilterField(String, Op)`
- `contains(String)`
- `equals(Object)`
- `equalsTo(String)`
- `hashCode()`
- `in(String)`
- `isNull(String)`
- `op()`
- `path()`
- `toString()`

검토한 판: `b3782301`
