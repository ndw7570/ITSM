# WriteTransactionFilter

원본: [WriteTransactionFilter.java](../../../../src/main/java/com/interxlab/frame/core/web/WriteTransactionFilter.java) · 지도: [architecture.md](../../../architecture.md)

이 파일의 문법: [component](../../../java-syntax.md#component) · [override](../../../java-syntax.md#override) · [extends](../../../java-syntax.md#extends) · [nested](../../../java-syntax.md#nested) · [constructor](../../../java-syntax.md#constructor) · [constant](../../../java-syntax.md#constant) · [lambda](../../../java-syntax.md#lambda) · [trycatch](../../../java-syntax.md#trycatch) · [throw](../../../java-syntax.md#throw) · [throws](../../../java-syntax.md#throws)

## 사람 칸

- 역할: GET · HEAD · OPTIONS 외 모든 요청을 트랜잭션으로 감싼다(Django `ATOMIC_REQUESTS`). 응답이 4xx · 5xx 면 되돌린다.
- 지킬 것:
  - 응답을 버퍼에 담았다가 확정(commit)한 뒤에 내보낸다. 확정이 실패하면 200 대신 `SERVER_ERROR` 를 쓴다.
  - Spring Security 뒤, 처리기 앞에서 돈다.
- 참여 흐름: [request](../../../architecture.md#request)
- 부르는 것: [errorwriter.md](errorwriter.md) · [requestidfilter.md](requestidfilter.md)
- 검증: [WriteTransactionTest](../../../../src/test/java/com/interxlab/frame/core/web/WriteTransactionTest.java)

## 기계 칸

공개 메서드:

- `WriteTransactionFilter(TransactionTemplate, ErrorWriter)`

검토한 판: `09a46858`
