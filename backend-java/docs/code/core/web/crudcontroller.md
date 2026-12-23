# CrudController

원본: [CrudController.java](../../../../src/main/java/com/interxlab/frame/core/web/CrudController.java) · 지도: [architecture.md](../../../architecture.md)

이 파일의 문법: [abstract](../../../java-syntax.md#abstract) · [generics](../../../java-syntax.md#generics) · [access](../../../java-syntax.md#access) · [constant](../../../java-syntax.md#constant) · [autowired](../../../java-syntax.md#autowired) · [mapping](../../../java-syntax.md#mapping) · [pathvariable](../../../java-syntax.md#pathvariable) · [requestparam](../../../java-syntax.md#requestparam) · [requestbody](../../../java-syntax.md#requestbody) · [responsestatus](../../../java-syntax.md#responsestatus) · [collections](../../../java-syntax.md#collections) · [lambda](../../../java-syntax.md#lambda) · [methodref](../../../java-syntax.md#methodref) · [stream](../../../java-syntax.md#stream) · [ternary](../../../java-syntax.md#ternary) · [switch](../../../java-syntax.md#switch) · [instanceof](../../../java-syntax.md#instanceof) · [throw](../../../java-syntax.md#throw) · [trycatch](../../../java-syntax.md#trycatch)

## 한눈에

목록 보기, 하나 보기, 만들기, 고치기, 지우기. 이 다섯 가지를 대신 해 주는 공용 틀이다. 업무 화면 쪽 컨트롤러는 "어느 표를, 어떤 모양으로 보여 줄지"만 적는다. 그러면 주소 다섯 개가 저절로 생긴다.

```text
  업무 컨트롤러 (예: 샘플 물품 ItemController)
  "표는 Item · 목록 모양은 이것 · 제목으로 검색 가능"
        │
        │ 이어받는다
        ▼
  CrudController ─── 아래 주소를 저절로 만든다
        │
        ├─ GET     /api/sample/items        목록 (한 쪽 20개, 최대 200개)
        ├─ GET     /api/sample/items/{id}   하나 보기
        ├─ POST    /api/sample/items        만들기
        ├─ PUT     /api/sample/items/{id}   통째로 고치기 ┐ 먼저 그 줄을 잠가
        ├─ PATCH   /api/sample/items/{id}   일부만 고치기 ┘ 동시에 고치는 것을 막음
        └─ DELETE  /api/sample/items/{id}   지우기 (실제로는 "지움" 표시만 함)
```

막는 것 세 가지:
- 모르는 검색어가 오면 거절한다(400).
- 지운 것까지 보는 모드는 관리자 이상만 쓴다(403).
- 쪽 나누기를 끈 목록은 1000줄이 넘으면 거절한다(400).

## 사람 칸

- 역할: 목록 · 상세 · 생성 · 수정 · 삭제를 한 곳에서 처리하는 공용 컨트롤러(Django 의 공용 뷰셋). 도메인 컨트롤러는 이 클래스를 잇고 값만 선언한다.
- 도메인이 채우는 것: `entityType` · `repository` · `listView`(목록 모양) · `detailView`(상세 모양) · `writeType` · `writeView` · `create` · `update`. 필요하면 `filterFields`(검색 조건) · `declaredRows`(기본 조건) · `defaultOrdering` · `selectList` · `selectDetail`(같이 읽을 연결) · `optionFields`(선택 목록 칸) · `unpagedByDefault` · `canViewDeleted`.
- 지킬 것:
  - 흐름 메서드(`list` · `retrieve` · `create` · `update` · `partialUpdate` · `destroy`)는 덮어쓰지 않는다(규칙 VIEW-3). 클래스에 나머지 동작의 역할 표 `@AllowedRoles` 를 단다(VIEW-1).
  - 쓰기는 `lockForWrite` 로 먼저 행을 잠근다. 지운 행에 쓰면 404.
  - 모르는 검색 조건은 400(`ordering` · `cursor` 포함). 삭제 모드(`soft_delete_mode`)는 GET 에서만, 관리자 이상만.
  - 페이지를 끈 목록 · 선택 목록은 `frame.paging.no-page-max-rows`(1000) 까지.
  - 읽기는 읽기 트랜잭션 안에서 돈다(지연 로딩 · 삭제 모드 필터가 같은 세션에 걸리도록).
- 참여 흐름: [list](../../../architecture.md#list) · [delete](../../../architecture.md#delete)
- 부르는 것: [crudqueries.md](crudqueries.md) · [filterfield.md](filterfield.md) · [envelopeadvice.md](envelopeadvice.md) · [successbody.md](successbody.md) · [SoftDeletes.java](../../../../src/main/java/com/interxlab/frame/core/entity/SoftDeletes.java) · [Removals.java](../../../../src/main/java/com/interxlab/frame/core/entity/Removals.java) · [FrameRepository.java](../../../../src/main/java/com/interxlab/frame/core/entity/FrameRepository.java) · [FrameProperties.java](../../../../src/main/java/com/interxlab/frame/config/FrameProperties.java)
- 부르는 곳: 도메인 컨트롤러(예: [ItemController](../../../../src/test/java/com/interxlab/frame/sample/web/ItemController.java))
- 검증: [SampleListTest](../../../../src/test/java/com/interxlab/frame/sample/SampleListTest.java) · [SampleWriteTest](../../../../src/test/java/com/interxlab/frame/sample/SampleWriteTest.java) · [SampleDeleteModeTest](../../../../src/test/java/com/interxlab/frame/sample/SampleDeleteModeTest.java) · [RowLockTest](../../../../src/test/java/com/interxlab/frame/sample/RowLockTest.java) · [UnpagedCapTest](../../../../src/test/java/com/interxlab/frame/sample/UnpagedCapTest.java) · [SampleFrameContractTest](../../../../src/test/java/com/interxlab/frame/sample/SampleFrameContractTest.java)

## 기계 칸

공개 메서드:

- `CrudController()`
- `create(JsonNode)`
- `destroy(long)`
- `list(MultiValueMap)`
- `partialUpdate(long, JsonNode)`
- `retrieve(long, MultiValueMap)`
- `update(long, JsonNode)`

검토한 판: `c5a7dabc`
