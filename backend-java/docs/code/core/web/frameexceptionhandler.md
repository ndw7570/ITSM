# FrameExceptionHandler

원본: [FrameExceptionHandler.java](../../../../src/main/java/com/interxlab/frame/core/web/FrameExceptionHandler.java) · 지도: [architecture.md](../../../architecture.md)

이 파일의 문법: [advice](../../../java-syntax.md#advice) · [exceptionhandler](../../../java-syntax.md#exceptionhandler) · [record](../../../java-syntax.md#record) · [nested](../../../java-syntax.md#nested) · [instanceof](../../../java-syntax.md#instanceof) · [stream](../../../java-syntax.md#stream) · [lambda](../../../java-syntax.md#lambda) · [throws](../../../java-syntax.md#throws)

## 사람 칸

- 역할: 컨트롤러 · 인터셉터에서 난 모든 예외를 에러 코드로 바꿔 실패 봉투로 쓴다.
- 바꾸는 표(주요): `FrameException` → 그 코드 · 입력 검증 실패 → `VALIDATION_FAILED` · 경로 변수 형 변환 실패 → 404 · 검색 값 형 변환 실패 → `INVALID_FILTER_VALUE` · 405 는 `Allow` 머리 포함 · 권한 예외 → `PERMISSION_DENIED` · Spring 상태 예외 → 같은 HTTP 상태의 첫 코드 · 나머지 → `SERVER_ERROR`(로그를 남기고 내용은 숨김).
- 지킬 것: 새 예외 종류가 500 으로 새지 않게 여기 표에 넣는다(K · C 검토에서 403 · 409 가 500 이 되던 결함 2건을 여기서 고쳤다).
- 참여 흐름: [request](../../../architecture.md#request)
- 부르는 것: [errorwriter.md](errorwriter.md) · [ErrorCodes.java](../../../../src/main/java/com/interxlab/frame/core/error/ErrorCodes.java) · [Names.java](../../../../src/main/java/com/interxlab/frame/core/text/Names.java)
- 검증: [ResponseShapeTest](../../../../src/test/java/com/interxlab/frame/core/web/ResponseShapeTest.java)

## 기계 칸

공개 메서드:

- `FrameExceptionHandler(ErrorWriter, ErrorCodes)`
- `handle(Exception, HttpServletRequest, HttpServletResponse)`

검토한 판: `79255994`
