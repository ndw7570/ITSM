# CrudQueries

원본: [CrudQueries.java](../../../../src/main/java/com/interxlab/frame/core/web/CrudQueries.java) · 지도: [architecture.md](../../../architecture.md)

이 파일의 문법: [component](../../../java-syntax.md#component) · [constructor](../../../java-syntax.md#constructor) · [generics](../../../java-syntax.md#generics) · [collections](../../../java-syntax.md#collections) · [optional](../../../java-syntax.md#optional) · [stream](../../../java-syntax.md#stream) · [lambda](../../../java-syntax.md#lambda) · [methodref](../../../java-syntax.md#methodref) · [ternary](../../../java-syntax.md#ternary)

## 사람 칸

- 역할: 공용 컨트롤러가 쓰는 조회 묶음. 건수 · 행 · 한 건 · 선택 목록을 Criteria 로 만든다.
- 지킬 것:
  - 목록은 번호를 먼저 고르고(페이지 적용), 행은 그 번호들로 다시 읽으며 엔티티 그래프로 연결을 같이 읽는다. 1:N 을 같이 읽어도 메모리 안 페이지 나누기가 일어나지 않는다.
  - 선택 목록은 선언한 칸만 고른다(프로젝션). 키는 스네이크 표기.
  - 행을 다시 읽은 뒤 번호 순서를 지킨다.
- 참여 흐름: [list](../../../architecture.md#list)
- 부르는 곳: [crudcontroller.md](crudcontroller.md)
- 검증: [SampleListTest](../../../../src/test/java/com/interxlab/frame/sample/SampleListTest.java)(쿼리 수 고정 · 선택 목록 칸)

## 기계 칸

공개 메서드:

- `CrudQueries(EntityManager)`
- `count(Class, Specification)`
- `one(Class, Specification, Object, List)`
- `options(Class, Specification, Sort, List, int)`
- `rows(Class, Specification, Sort, int, int, List)`

검토한 판: `ce13a6d2`
