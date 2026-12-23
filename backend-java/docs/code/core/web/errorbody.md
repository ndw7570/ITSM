# ErrorBody

원본: [ErrorBody.java](../../../../src/main/java/com/interxlab/frame/core/web/ErrorBody.java) · 지도: [architecture.md](../../../architecture.md)

이 파일의 문법: [record](../../../java-syntax.md#record) · [generics](../../../java-syntax.md#generics)

## 사람 칸

- 역할: 실패 응답 봉투의 모양(record). `success:false · code · code_no · message · errors[] · request_id`.
- 쓰는 곳: [errorwriter.md](errorwriter.md)

## 기계 칸

공개 메서드:

- `ErrorBody(boolean, String, int, String, List, String)`
- `code()`
- `codeNo()`
- `equals(Object)`
- `errors()`
- `hashCode()`
- `message()`
- `requestId()`
- `success()`
- `toString()`

검토한 판: `0bdad297`
