# EnvelopeAdvice

원본: [EnvelopeAdvice.java](../../../../src/main/java/com/interxlab/frame/core/web/EnvelopeAdvice.java) · 지도: [architecture.md](../../../architecture.md)

이 파일의 문법: [advice](../../../java-syntax.md#advice) · [override](../../../java-syntax.md#override) · [interface](../../../java-syntax.md#interface) · [static](../../../java-syntax.md#static) · [generics](../../../java-syntax.md#generics) · [collections](../../../java-syntax.md#collections) · [instanceof](../../../java-syntax.md#instanceof) · [ternary](../../../java-syntax.md#ternary) · [throw](../../../java-syntax.md#throw)

## 사람 칸

- 역할: 성공 응답을 봉투(`success · code · code_no · message · meta · results`)로 감싼다. 컨트롤러가 반환한 값에 자동으로 걸린다.
- 지킬 것:
  - 이미 봉투(`SuccessBody` · `ErrorBody`)면 그대로 둔다. 2xx 만 감싼다. 201 이면 코드 `CREATED`.
  - 메시지를 넣어야 하면 컨트롤러가 `envelope(body, status, message)` 로 직접 만든다(예: 삭제 응답).
- 참여 흐름: [request](../../../architecture.md#request) · [delete](../../../architecture.md#delete)
- 부르는 것: [successbody.md](successbody.md) · [CoreCodes.java](../../../../src/main/java/com/interxlab/frame/core/error/CoreCodes.java)
- 검증: [ResponseShapeTest](../../../../src/test/java/com/interxlab/frame/core/web/ResponseShapeTest.java)

## 기계 칸

공개 메서드:

- `EnvelopeAdvice()`
- `beforeBodyWrite(Object, MethodParameter, MediaType, Class, ServerHttpRequest, ServerHttpResponse)`
- `envelope(Object, int)`
- `envelope(Object, int, String)`
- `supports(MethodParameter, Class)`

검토한 판: `9be93fa9`
