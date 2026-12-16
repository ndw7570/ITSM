package com.interxlab.frame.core.security;

import static org.assertj.core.api.Assertions.assertThat;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;

import java.time.Clock;
import java.time.Duration;
import java.time.Instant;
import java.time.ZoneOffset;

import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.AutoConfigureMockMvc;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.http.HttpHeaders;
import org.springframework.http.MediaType;
import org.springframework.mock.web.MockHttpServletResponse;
import org.springframework.test.web.servlet.MockMvc;
import org.springframework.test.web.servlet.request.MockHttpServletRequestBuilder;
import org.springframework.transaction.annotation.Transactional;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.interxlab.frame.config.FrameProperties.Rate;
import com.interxlab.frame.core.web.ProxyHeaders;
import com.interxlab.frame.users.TestAccounts;
import com.interxlab.frame.users.entity.Tier;

@SpringBootTest(properties = {
        "frame.rate-limits.anon=3/min",
        "frame.rate-limits.user=4/min",
        "frame.rate-limits.login=2/min"})
@AutoConfigureMockMvc
@Transactional
class RateLimitTest {

    @Autowired
    MockMvc mvc;
    @Autowired
    TestAccounts accounts;
    @Autowired
    ObjectMapper json;

    private MockHttpServletResponse send(MockHttpServletRequestBuilder request, String clientIp) throws Exception {
        return mvc.perform(request.header(ProxyHeaders.FORWARDED_FOR, clientIp)).andReturn().getResponse();
    }

    private MockHttpServletRequestBuilder login() {
        return post("/users/auth/login").contentType(MediaType.APPLICATION_JSON)
                .content("{\"username\":\"nobody\",\"password\":\"wrong-password-1\"}");
    }

    @Test
    void theThirdLoginAttemptFromOneAddressIsRefusedWithRetryAfter() throws Exception {
        assertThat(send(login(), "203.0.113.11").getStatus()).isEqualTo(401);
        assertThat(send(login(), "203.0.113.11").getStatus()).isEqualTo(401);

        MockHttpServletResponse third = send(login(), "203.0.113.11");
        JsonNode body = json.readTree(third.getContentAsString(java.nio.charset.StandardCharsets.UTF_8));

        assertThat(third.getStatus()).isEqualTo(429);
        assertThat(body.path("code").asText()).isEqualTo("RATE_LIMITED");
        assertThat(body.path("code_no").asInt()).isEqualTo(42901);
        assertThat(Integer.parseInt(third.getHeader(HttpHeaders.RETRY_AFTER))).isBetween(1, 60);
        assertThat(send(login(), "203.0.113.12").getStatus()).isEqualTo(401);
    }

    @Test
    void aSpoofedLeftmostAddressDoesNotBuyMoreAttempts() throws Exception {
        send(login(), "198.51.100.1, 203.0.113.21");
        send(login(), "198.51.100.2, 203.0.113.21");

        assertThat(send(login(), "198.51.100.3, 203.0.113.21").getStatus()).isEqualTo(429);
    }

    @Test
    void anonymousCallersAreCountedByAddress() throws Exception {
        for (int i = 0; i < 3; i++) {
            assertThat(send(get("/probe/client"), "203.0.113.31").getStatus()).isEqualTo(200);
        }

        assertThat(send(get("/probe/client"), "203.0.113.31").getStatus()).isEqualTo(429);
        assertThat(send(get("/probe/client"), "203.0.113.32").getStatus()).isEqualTo(200);
    }

    @Test
    void signedInCallersAreCountedByAccountNotAddress() throws Exception {
        String bearer = accounts.bearerFor("rl-member", Tier.USER, null);
        String other = accounts.bearerFor("rl-other", Tier.USER, null);

        for (int i = 0; i < 4; i++) {
            assertThat(send(get("/users/me").header(HttpHeaders.AUTHORIZATION, bearer), "203.0.113.4" + i).getStatus()).isEqualTo(200);
        }

        assertThat(send(get("/users/me").header(HttpHeaders.AUTHORIZATION, bearer), "203.0.113.49").getStatus()).isEqualTo(429);
        assertThat(send(get("/users/me").header(HttpHeaders.AUTHORIZATION, other), "203.0.113.49").getStatus()).isEqualTo(200);
    }

    @Test
    void theWindowSlides() {
        MutableClock clock = new MutableClock();
        RateLimiter limiter = new RateLimiter(clock);
        Rate twoPerMinute = Rate.parse("2/min");

        assertThat(limiter.waitSeconds("k", twoPerMinute)).isEmpty();
        clock.advance(Duration.ofSeconds(20));
        assertThat(limiter.waitSeconds("k", twoPerMinute)).isEmpty();
        assertThat(limiter.waitSeconds("k", twoPerMinute)).hasValue(40);
        clock.advance(Duration.ofSeconds(41));
        assertThat(limiter.waitSeconds("k", twoPerMinute)).isEmpty();
    }

    private static final class MutableClock extends Clock {

        private Instant now = Instant.parse("2026-01-01T00:00:00Z");

        void advance(Duration by) {
            now = now.plus(by);
        }

        @Override
        public java.time.ZoneId getZone() {
            return ZoneOffset.UTC;
        }

        @Override
        public Clock withZone(java.time.ZoneId zone) {
            return this;
        }

        @Override
        public Instant instant() {
            return now;
        }
    }
}
