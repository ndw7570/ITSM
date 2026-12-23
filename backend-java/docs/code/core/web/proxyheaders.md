# ProxyHeaders

원본: [ProxyHeaders.java](../../../../src/main/java/com/interxlab/frame/core/web/ProxyHeaders.java) · 지도: [architecture.md](../../../architecture.md)

이 파일의 문법: [component](../../../java-syntax.md#component) · [order](../../../java-syntax.md#order) · [override](../../../java-syntax.md#override) · [extends](../../../java-syntax.md#extends) · [nested](../../../java-syntax.md#nested) · [constructor](../../../java-syntax.md#constructor) · [super](../../../java-syntax.md#super) · [stream](../../../java-syntax.md#stream) · [methodref](../../../java-syntax.md#methodref) · [lambda](../../../java-syntax.md#lambda) · [ternary](../../../java-syntax.md#ternary)

## 사람 칸

- 역할: 앞단 프록시 뒤에서 손님 주소와 HTTPS 여부를 바로잡는다(Django `NUM_PROXIES` 와 같은 셈).
- 지킬 것:
  - `frame.proxy.count`(환경변수 `FRAME_PROXY_COUNT`) 가 0 이면 전달 헤더를 믿지 않는다.
  - n 이면 `X-Forwarded-For` 오른쪽에서 n 번째를 손님 주소로 쓴다. 왼쪽 주소를 지어내도 통하지 않는다.
  - `X-Forwarded-Proto` 로 HTTPS 를 판단한다. 그래서 프록시에서 이미 HTTPS 면 다시 HTTPS 로 보내지 않는다.
  - Spring Security 보다 먼저 돈다(`HIGHEST_PRECEDENCE + 1`).
- 참여 흐름: [request](../../../architecture.md#request)
- 부르는 곳: 횟수 제한 [RateLimitGate.java](../../../../src/main/java/com/interxlab/frame/core/security/RateLimitGate.java) 이 바로잡힌 주소를 쓴다
- 검증: [ProxyHeadersTest](../../../../src/test/java/com/interxlab/frame/core/web/ProxyHeadersTest.java) · [RateLimitTest](../../../../src/test/java/com/interxlab/frame/core/security/RateLimitTest.java)

## 기계 칸

공개 메서드:

- `ProxyHeaders(FrameProperties)`
- `clientOf(String, String, int)`

검토한 판: `971d3024`
