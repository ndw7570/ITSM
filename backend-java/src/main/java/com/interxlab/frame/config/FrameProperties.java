package com.interxlab.frame.config;

import java.time.Duration;
import java.util.Collections;
import java.util.LinkedHashMap;
import java.util.Map;
import java.util.regex.Pattern;

import org.springframework.boot.context.properties.ConfigurationProperties;
import org.springframework.boot.context.properties.bind.DefaultValue;

import com.interxlab.frame.users.security.CurrentUser;

@ConfigurationProperties("frame")
public record FrameProperties(
        @DefaultValue Map<String, String> roles,
        @DefaultValue Security security,
        @DefaultValue Paging paging,
        @DefaultValue RateLimits rateLimits,
        Proxy proxy,
        Jwt jwt) {

    private static final Pattern ROLE_CODE = Pattern.compile("^[a-z][a-z0-9_]{0,19}$");

    public FrameProperties {
        roles = Collections.unmodifiableMap(new LinkedHashMap<>(roles));
        roles.forEach((code, name) -> {
            if (!ROLE_CODE.matcher(code).matches() || CurrentUser.ROLE_ALL.equals(code)) {
                throw new IllegalStateException("frame.roles 의 역할 코드 「" + code + "」 는 소문자 · 숫자 · 밑줄 20자 이내이고 「all」 이 아니어야 합니다");
            }
            if (name == null || name.isBlank()) {
                throw new IllegalStateException("frame.roles 의 역할 「" + code + "」 에 이름이 없습니다");
            }
        });
        if (jwt == null) {
            throw new IllegalStateException("frame.jwt 설정이 없습니다");
        }
        if (proxy == null) {
            throw new IllegalStateException("frame.proxy.count 설정이 없습니다(환경변수 FRAME_PROXY_COUNT). 앞단 프록시가 없으면 0 을 적습니다");
        }
    }

    public record Security(
            @DefaultValue("true") boolean httpsRedirect,
            @DefaultValue("31536000") long hstsSeconds,
            @DefaultValue("false") boolean hstsPreload) {
    }

    public record Paging(
            @DefaultValue("20") int pageSize,
            @DefaultValue("200") int maxPageSize,
            @DefaultValue("1000") int noPageMaxRows) {

        public Paging {
            if (pageSize < 1 || maxPageSize < pageSize || noPageMaxRows < 1) {
                throw new IllegalStateException("frame.paging 값이 맞지 않습니다: page-size >= 1, max-page-size >= page-size, no-page-max-rows >= 1");
            }
        }
    }

    public record Proxy(int count) {

        public Proxy {
            if (count < 0 || count > 10) {
                throw new IllegalStateException("frame.proxy.count 는 0 ~ 10 이어야 합니다");
            }
        }
    }

    public record RateLimits(
            @DefaultValue("30/min") String anon,
            @DefaultValue("1000/hour") String user,
            @DefaultValue("5/min") String login) {

        public RateLimits {
            Rate.parse(anon);
            Rate.parse(user);
            Rate.parse(login);
        }
    }

    public record Rate(int count, Duration period) {

        private static final Pattern FORMAT = Pattern.compile("^([1-9][0-9]{0,8})/(sec|min|hour|day)$");

        public static Rate parse(String raw) {
            var match = raw == null ? null : FORMAT.matcher(raw);
            if (match == null || !match.matches()) {
                throw new IllegalStateException("frame.rate-limits 값 「" + raw + "」 은 「횟수/sec|min|hour|day」 형식이어야 합니다");
            }
            Duration period = switch (match.group(2)) {
                case "sec" -> Duration.ofSeconds(1);
                case "min" -> Duration.ofMinutes(1);
                case "hour" -> Duration.ofHours(1);
                default -> Duration.ofDays(1);
            };
            return new Rate(Integer.parseInt(match.group(1)), period);
        }
    }

    public record Jwt(
            String secret,
            @DefaultValue("30m") Duration accessTtl,
            @DefaultValue("7d") Duration refreshTtl) {

        public Jwt {
            if (secret == null || secret.length() < 32) {
                throw new IllegalStateException("frame.jwt.secret 은 32자 이상이어야 합니다(환경변수 JWT_SECRET)");
            }
        }
    }
}
