# Java 문법 풀이

이 저장소 코드에 나오는 Java 문법과 `@` 표시를 쉬운 말로 푼다. 예는 모두 우리 코드에서 가져왔다. 각 파일 설명(`docs/code/...`)의 「이 파일의 문법」 줄이 이 문서의 칸으로 바로 이어진다. 지도: [architecture.md](architecture.md)

- 칸 제목은 영어 소문자 한 단어다. 링크 주소가 `java-syntax.md#제목` 이 되기 때문이다.
- 새 문법이 코드에 처음 나오면 여기에 칸을 하나 더하고, 그 파일 설명에서 링크를 건다.

## 차례

- 틀 만들기: [class](#class) · [record](#record) · [enum](#enum) · [interface](#interface) · [extends](#extends) · [abstract](#abstract) · [nested](#nested) · [constructor](#constructor) · [super](#super)
- 붙이는 말: [access](#access) · [static](#static) · [final](#final) · [constant](#constant)
- 자료형: [generics](#generics) · [collections](#collections) · [optional](#optional) · [null](#null)
- 식: [lambda](#lambda) · [methodref](#methodref) · [stream](#stream) · [ternary](#ternary) · [switch](#switch) · [instanceof](#instanceof)
- 예외: [throw](#throw) · [throws](#throws) · [trycatch](#trycatch)
- `@` 표시: [annotation](#annotation) · [override](#override) · [component](#component) · [autowired](#autowired) · [order](#order) · [restcontroller](#restcontroller) · [mapping](#mapping) · [pathvariable](#pathvariable) · [requestparam](#requestparam) · [requestbody](#requestbody) · [responsestatus](#responsestatus) · [advice](#advice) · [exceptionhandler](#exceptionhandler) · [public](#public)

## class

`class 이름 { ... }`. 값(필드)과 할 일(메서드)을 한 묶음으로 담는 설계도다. 실제 물건은 `new 이름(...)` 으로 만든다.

```java
public class Messages {
    private final MessageSource source;
    public String of(ErrorCode code) { ... }
}
```

## record

`record 이름(칸1, 칸2) { }`. 값만 담는 클래스를 한 줄로 쓰는 법이다. 칸을 읽는 메서드, 같은지 비교(`equals`), 글자로 보이기(`toString`)를 Java 가 알아서 만든다. 만든 뒤에는 값을 바꿀 수 없다.

```java
public record FilterField(String path, Op op) { }
```

- `new FilterField("title", Op.CONTAINS)` 로 만들고, `field.path()` 로 읽는다.

## enum

`enum 이름 { 값1, 값2 }`. 고를 수 있는 값이 정해져 있을 때 그 목록을 적는다. 목록 밖의 값은 넣을 수 없다.

```java
public enum Op { EQUALS, CONTAINS, IN, IS_NULL }
```

## interface

`class A implements B`. B 라는 약속(이런 메서드를 갖춘다)을 A 가 지키겠다는 뜻이다. 약속한 메서드는 A 가 직접 채운다.

```java
public class EnvelopeAdvice implements ResponseBodyAdvice<Object> { ... }
```

- Spring 은 `ResponseBodyAdvice` 약속을 지킨 클래스를 찾아, 응답을 내보내기 전에 부른다.

## extends

`class A extends B`. B 가 이미 가진 것을 A 가 그대로 물려받고, 필요한 부분만 바꾼다.

```java
public class RequestIdFilter extends OncePerRequestFilter { ... }
```

- `OncePerRequestFilter`(Spring 의 "요청마다 한 번만 도는 필터")를 물려받아 `doFilterInternal` 하나만 채운다.

## abstract

`abstract class` 는 그대로는 못 쓰고 물려받아야만 쓰는 클래스다. `abstract` 메서드는 몸통 없이 이름만 있고, 물려받는 쪽이 꼭 채워야 한다.

```java
public abstract class CrudController<E extends SoftDeleteEntity, W> {
    protected abstract Class<E> entityType();
}
```

- 업무 컨트롤러가 `entityType()` 을 안 채우면 컴파일이 안 된다. 빠뜨릴 수가 없다.

## nested

클래스 안에 클래스를 또 둔다. 바깥 클래스에서만 쓰는 작은 도우미일 때 쓴다.

```java
public class ProxyHeaders extends OncePerRequestFilter {
    private static final class Behind extends HttpServletRequestWrapper { ... }
}
```

## constructor

클래스 이름과 같은 메서드다. `new` 로 만들 때 한 번 돈다. `this.칸 = 값` 은 "이 물건의 칸에 받은 값을 넣는다"는 뜻이다.

```java
public Messages(MessageSource source) {
    this.source = source;
}
```

- Spring 은 생성자에 적힌 재료(`MessageSource`)를 알아서 찾아 넣어 준다.

## super

물려준 쪽(부모 클래스)을 가리킨다. `super(...)` 는 부모의 생성자를, `super.메서드()` 는 부모의 원래 메서드를 부른다.

## access

누가 쓸 수 있는지 정한다.
- `public`: 어디서나.
- `protected`: 같은 패키지와 물려받은 클래스만.
- `private`: 이 클래스 안에서만.

```java
protected abstract Class<E> entityType();
private static final String IS_DELETED = "is_deleted";
```

## static

물건(인스턴스)이 아니라 클래스 자체에 붙는다. `new` 없이 `클래스이름.이름` 으로 바로 쓴다.

```java
public static FilterField contains(String path) { ... }
```

- `FilterField.contains("title")` 처럼 부른다.

## final

한 번 넣으면 못 바꾼다. 필드에 붙이면 생성자에서 넣은 값이 끝까지 간다. 클래스에 붙이면 아무도 물려받을 수 없다.

## constant

`static final` 을 함께 쓰면 상수다. 이름은 대문자와 `_` 로 쓴다.

```java
public static final String PAGE_SIZE = "page_size";
```

## generics

`<타입>`. "무엇을 담는지"를 꺾쇠 안에 적는다. `List<String>` 은 글자만 담는 목록이다. 틀린 타입을 넣으면 컴파일에서 걸린다.

```java
public abstract class CrudController<E extends SoftDeleteEntity, W> { ... }
```

- `E`, `W` 는 칸을 비워 둔 이름이다. 물려받는 쪽이 `CrudController<Item, ItemWrite>` 처럼 채운다.
- `E extends SoftDeleteEntity`: E 에는 `SoftDeleteEntity` 를 물려받은 것만 올 수 있다.
- `<?>`: 무엇이든 상관없다는 뜻이다. 예: `Collection<?>`.

## collections

여러 값을 담는 그릇이다.
- `List`: 순서 있는 목록.
- `Set`: 겹치지 않는 모음.
- `Map`: 이름 → 값 짝.
- `List.of(...)`, `Set.of(...)`, `Map.of(...)`: 바꿀 수 없는 그릇을 바로 만든다.
- `new ArrayList<>()`: 나중에 더할 수 있는 빈 목록을 만든다. `<>` 안은 왼쪽을 보고 Java 가 채운다.

```java
private static final Set<String> READ_METHODS = Set.of("GET", "HEAD", "OPTIONS");
```

## optional

`Optional<T>`. "있을 수도, 없을 수도 있는 값"을 담는 상자다. 비었는지 먼저 확인하게 만들어서 `null` 실수를 줄인다.

```java
public <E> Optional<E> one(Class<E> type, Specification<E> spec, Object id, List<String> graph) { ... }
```

## null

"값이 없음"이다. `null` 에서 메서드를 부르면 프로그램이 멈추므로(`NullPointerException`) `x != null` 로 먼저 확인한다.

## lambda

`매개변수 -> 할 일`. 이름 없는 짧은 함수다. 다른 메서드에 "이렇게 해 줘"를 넘길 때 쓴다.

```java
.filter(c -> c.status() == status)
```

- "c 를 받아서, c 의 상태가 status 와 같으면 남긴다"는 뜻이다.
- 할 일이 여러 줄이면 `status -> { ... }` 처럼 중괄호로 묶는다.

## methodref

`클래스::메서드`. 람다를 더 짧게 쓴 것이다. 메서드 하나를 그대로 넘길 때 쓴다.

```java
.map(String::strip)
```

- `s -> s.strip()` 과 같다. 앞뒤 공백을 지운다.

## stream

목록을 한 줄씩 흘려 보내며 거르고(`filter`) 바꾸고(`map`) 모으는(`toList`) 사슬이다. 위에서 아래로 읽으면 된다.

```java
List<String> hops = Arrays.stream(forwardedFor.split(","))
        .map(String::strip)
        .filter(h -> !h.isEmpty())
        .toList();
```

- 쉼표로 자르고 → 공백을 지우고 → 빈 것은 버리고 → 목록으로 모은다.
- `findFirst()`: 첫 번째 것만 꺼낸다(없을 수 있어 `Optional`). `orElse(x)`: 없으면 x.

## ternary

`조건 ? 참일 때 : 거짓일 때`. 짧은 if-else 를 한 줄로 쓴다.

```java
ErrorCode code = status == 201 ? CoreCodes.CREATED : CoreCodes.OK;
```

## switch

`switch (값) { case A -> 결과; ... }`. 값에 따라 갈라서 결과 하나를 낸다. `->` 오른쪽이 그 경우의 결과다. enum 의 모든 값을 다루지 않으면 컴파일이 안 된다.

```java
return switch (field.op()) {
    case IN -> path.in(...);
    case IS_NULL -> ...;
    case CONTAINS -> ...;
    case EQUALS -> ...;
};
```

## instanceof

`x instanceof 타입 이름`. x 가 그 타입인지 묻고, 맞으면 그 타입으로 바꾼 것을 `이름` 에 담아 바로 쓴다.

```java
if (ex instanceof FrameException frame) {
    ...
}
```

- 예외가 `FrameException` 이면 `frame` 이라는 이름으로 그 안의 값을 꺼내 쓴다.

## throw

`throw new 예외(...)`. 여기서 멈추고 예외를 위로 던진다. 우리 코드에서는 던진 예외를 [FrameExceptionHandler](code/core/web/frameexceptionhandler.md) 가 받아 에러 응답으로 바꾼다.

```java
throw new FrameException(CoreCodes.NOT_FOUND, "없는 페이지입니다.");
```

## throws

메서드 이름 뒤 `throws 예외`. "이 메서드는 이 예외를 던질 수 있다"는 표시다. 부르는 쪽이 받아서 처리하거나 다시 넘겨야 한다.

```java
protected void doFilterInternal(...) throws ServletException, IOException { ... }
```

## trycatch

`try { 해 볼 일 } catch (예외 이름) { 실패했을 때 }`. 예외가 나면 `catch` 로 넘어간다. `catch (A | B ex)` 는 A 나 B 둘 중 하나면 받는다.

```java
try {
    chain.doFilter(request, buffered);
} catch (IOException | ServletException ex) {
    throw new FilterFailure(ex);
}
```

## annotation

`@이름`. 클래스나 메서드나 매개변수에 붙이는 표시다. 그 자체로는 아무 일도 안 한다. Spring 같은 도구가 이 표시를 읽고 동작을 정한다. 아래 칸이 우리 코드에 나오는 표시들이다.

## override

`@Override`. "물려받은(또는 약속한) 메서드를 내가 다시 채운다"는 표시다. 이름을 틀리게 쓰면 컴파일에서 알려 준다.

## component

`@Component`. Spring 이 이 클래스를 하나 만들어 들고 있다가, 필요한 곳에 넣어 준다. 이렇게 Spring 이 관리하는 물건을 빈(bean)이라 부른다.

## autowired

`@Autowired`. "이 칸에 맞는 빈을 Spring 이 넣어 달라"는 표시다. 우리 코드는 보통 생성자로 받는다. `CrudController` 는 물려받는 쪽 생성자를 단순하게 두려고 칸에 붙여 쓴다.

## order

`@Order(숫자)`. 필터처럼 여러 개가 줄 서서 도는 것의 순서를 정한다. 숫자가 작을수록 먼저 돈다. `Ordered.HIGHEST_PRECEDENCE` 가 맨 앞이다.

## restcontroller

`@RestController`. 이 클래스가 웹 주소를 받는 컨트롤러이고, 돌려주는 값을 JSON 으로 바꿔 보낸다는 표시다.

## mapping

주소와 메서드를 잇는 표시다.
- `@RequestMapping("/error")`: 이 주소의 모든 방식(GET, POST 등).
- `@GetMapping`, `@PostMapping`, `@PutMapping`, `@PatchMapping`, `@DeleteMapping`: 그 방식 하나만.
- 괄호 안 주소는 클래스에 붙은 주소 뒤에 이어진다. 예: 클래스 `/api/sample/items` + 메서드 `/{id}`.

## pathvariable

`@PathVariable long id`. 주소 안의 `{id}` 자리 값을 꺼내 매개변수에 넣는다. `/items/7` 이면 id = 7.

## requestparam

`@RequestParam`. 주소 뒤 `?이름=값` 을 꺼낸다. `MultiValueMap` 으로 받으면 모든 검색어를 한꺼번에, 같은 이름이 여러 번 와도 다 받는다.

## requestbody

`@RequestBody`. 요청 본문(보통 JSON)을 매개변수로 받는다.

## responsestatus

`@ResponseStatus(HttpStatus.CREATED)`. 성공했을 때 보낼 상태 번호를 정한다. CREATED 는 201(만들었음)이다.

## advice

`@RestControllerAdvice`. 모든 컨트롤러에 공통으로 끼어드는 클래스라는 표시다. 우리 코드에서는 두 곳에 쓴다.
- 성공 응답 감싸기: [EnvelopeAdvice](code/core/web/envelopeadvice.md).
- 예외를 에러 응답으로 바꾸기: [FrameExceptionHandler](code/core/web/frameexceptionhandler.md).
- `basePackages = "com.interxlab"`: 우리 패키지의 컨트롤러에만 끼어든다.

## exceptionhandler

`@ExceptionHandler(예외.class)`. 컨트롤러에서 그 예외가 나면 이 메서드가 받아서 응답을 만든다.

## public

`@Public`. 우리가 만든 표시다(Java 의 `public` 과 다르다). 로그인 없이 누구나 부를 수 있는 주소라는 뜻이다. 이 표시도 역할 표시도 없는 주소는 막힌다. 위치: [Public.java](../src/main/java/com/interxlab/frame/core/security/Public.java)
