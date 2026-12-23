# RequestIdFilter

원본: [RequestIdFilter.java](../../../../src/main/java/com/interxlab/frame/core/web/RequestIdFilter.java) · 지도: [architecture.md](../../../architecture.md)

이 파일의 문법: [component](../../../java-syntax.md#component) · [order](../../../java-syntax.md#order) · [override](../../../java-syntax.md#override) · [extends](../../../java-syntax.md#extends) · [constant](../../../java-syntax.md#constant) · [instanceof](../../../java-syntax.md#instanceof) · [ternary](../../../java-syntax.md#ternary) · [throws](../../../java-syntax.md#throws)

## 사람 칸

- 역할: 요청마다 요청 번호를 정한다. 들어온 `X-Request-ID` 가 안전한 글자(영문 · 숫자 · `._-` 100자 이내)면 그대로, 아니면 새로 만든다. 응답 머리와 실패 봉투의 `request_id` 에 쓴다.
- 지킬 것: 필터 순서 맨 앞(`HIGHEST_PRECEDENCE`).
- 참여 흐름: [request](../../../architecture.md#request)
- 부르는 곳: [errorwriter.md](errorwriter.md) · [frameexceptionhandler.md](frameexceptionhandler.md) · [writetransactionfilter.md](writetransactionfilter.md)
- 검증: [ResponseShapeTest](../../../../src/test/java/com/interxlab/frame/core/web/ResponseShapeTest.java)

## 기계 칸

공개 메서드:

- `RequestIdFilter()`
- `of(HttpServletRequest)`

검토한 판: `693ce5d7`
