# FrameErrorController

원본: [FrameErrorController.java](../../../../src/main/java/com/interxlab/frame/core/web/FrameErrorController.java) · 지도: [architecture.md](../../../architecture.md)

이 파일의 문법: [public](../../../java-syntax.md#public) · [restcontroller](../../../java-syntax.md#restcontroller) · [mapping](../../../java-syntax.md#mapping) · [interface](../../../java-syntax.md#interface) · [constructor](../../../java-syntax.md#constructor) · [instanceof](../../../java-syntax.md#instanceof) · [stream](../../../java-syntax.md#stream) · [lambda](../../../java-syntax.md#lambda) · [throws](../../../java-syntax.md#throws)

## 사람 칸

- 역할: 서블릿 오류 경로(`/error`)도 같은 실패 봉투로 답한다. 처리기에 닿기 전에 난 오류(필터 등)가 여기로 온다.
- 지킬 것: `@Public`. 상태가 400 미만이거나 없으면 500 으로 본다.
- 부르는 것: [errorwriter.md](errorwriter.md)
- 검증: [ResponseShapeTest](../../../../src/test/java/com/interxlab/frame/core/web/ResponseShapeTest.java)

## 기계 칸

공개 메서드:

- `FrameErrorController(ErrorWriter, ErrorCodes)`
- `error(HttpServletRequest, HttpServletResponse)`

검토한 판: `220b5b3f`
