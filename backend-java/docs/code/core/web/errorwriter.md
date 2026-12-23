# ErrorWriter

원본: [ErrorWriter.java](../../../../src/main/java/com/interxlab/frame/core/web/ErrorWriter.java) · 지도: [architecture.md](../../../architecture.md)

이 파일의 문법: [component](../../../java-syntax.md#component) · [constructor](../../../java-syntax.md#constructor) · [final](../../../java-syntax.md#final) · [throws](../../../java-syntax.md#throws) · [ternary](../../../java-syntax.md#ternary)

## 사람 칸

- 역할: 실패 응답을 JSON 으로 쓰는 한 곳. 예외 처리기 · 보안 실패 처리기 · 오류 경로 · 쓰기 트랜잭션 필터가 모두 이것을 쓴다(오류는 항상 JSON).
- 지킬 것: 버퍼를 비우고 상태 · 요청 번호 머리 · JSON 형식을 정한다. 메시지가 없으면 [messages.md](messages.md) 에서 에러 코드의 메시지를 찾는다.
- 참여 흐름: [request](../../../architecture.md#request)
- 부르는 곳: [frameexceptionhandler.md](frameexceptionhandler.md) · [frameerrorcontroller.md](frameerrorcontroller.md) · [writetransactionfilter.md](writetransactionfilter.md) · [SecurityErrors.java](../../../../src/main/java/com/interxlab/frame/core/security/SecurityErrors.java)
- 검증: [ResponseShapeTest](../../../../src/test/java/com/interxlab/frame/core/web/ResponseShapeTest.java)

## 기계 칸

공개 메서드:

- `ErrorWriter(ObjectMapper, Messages)`
- `write(HttpServletRequest, HttpServletResponse, ErrorCode, String, List)`

검토한 판: `ef1f1811`
