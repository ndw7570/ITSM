# SuccessBody

원본: [SuccessBody.java](../../../../src/main/java/com/interxlab/frame/core/web/SuccessBody.java) · 지도: [architecture.md](../../../architecture.md)

이 파일의 문법: [record](../../../java-syntax.md#record) · [generics](../../../java-syntax.md#generics)

## 사람 칸

- 역할: 성공 응답 봉투의 모양(record). JSON 키는 스네이크 표기(`code_no`).
- 쓰는 곳: [envelopeadvice.md](envelopeadvice.md) · [crudcontroller.md](crudcontroller.md)(페이지 목록의 `meta`)

## 기계 칸

공개 메서드:

- `SuccessBody(boolean, String, int, String, Map, Object)`
- `code()`
- `codeNo()`
- `equals(Object)`
- `hashCode()`
- `message()`
- `meta()`
- `results()`
- `success()`
- `toString()`

검토한 판: `87ec0f3c`
