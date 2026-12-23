# Messages

원본: [Messages.java](../../../../src/main/java/com/interxlab/frame/core/web/Messages.java) · 지도: [architecture.md](../../../architecture.md)

이 파일의 문법: [component](../../../java-syntax.md#component) · [constructor](../../../java-syntax.md#constructor) · [final](../../../java-syntax.md#final)

## 사람 칸

- 역할: 에러 코드의 메시지를 `messages.properties`(키 `error.코드이름`)에서 찾고, 없으면 코드표의 기본 문구를 쓴다. 문구를 바꾸려면 코드를 고치지 않고 이 파일만 고친다.
- 쓰는 곳: [errorwriter.md](errorwriter.md)
- 검증: [MessageOverrideTest](../../../../src/test/java/com/interxlab/frame/core/web/MessageOverrideTest.java)

## 기계 칸

공개 메서드:

- `Messages(MessageSource)`
- `of(ErrorCode)`

검토한 판: `cdc8a66c`
