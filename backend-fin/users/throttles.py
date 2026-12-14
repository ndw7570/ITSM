from rest_framework.throttling import AnonRateThrottle


class LoginRateThrottle(AnonRateThrottle):
    """
    로그인 전용 한도.

    비밀번호를 맞히려는 시도는 일반 조회와 성격이 달라 훨씬 낮은 한도가 필요하다.
    rate 값은 settings 의 DEFAULT_THROTTLE_RATES['login'] 에서 온다.

    AnonRateThrottle 을 상속하는 이유:
    - 로그인 시점에는 아직 인증 전이라 IP 기준으로 세는 것이 맞다
    - ScopedRateThrottle 은 뷰의 throttle_scope 를 읽어 self.scope 를 덮어쓰므로
      클래스 속성 scope 가 무시된다
    """
    scope = "login"