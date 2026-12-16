package com.interxlab.frame.core.security;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.header;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.regex.Pattern;
import java.util.stream.Stream;

import org.junit.jupiter.api.Nested;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.context.properties.bind.Bindable;
import org.springframework.boot.context.properties.bind.Binder;
import org.springframework.boot.context.properties.source.MapConfigurationPropertySource;
import org.springframework.boot.test.autoconfigure.web.servlet.AutoConfigureMockMvc;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.http.HttpHeaders;
import org.springframework.test.web.servlet.MockMvc;
import org.springframework.transaction.annotation.Transactional;

import com.interxlab.frame.config.FrameProperties;
import com.interxlab.frame.users.TestAccounts;
import com.interxlab.frame.users.entity.Tier;

class SafeDefaultsTest {

    private static final String SECRET = "test-only-synthetic-signing-key-0123456789";

    private static FrameProperties bind(Map<String, String> given) {
        Map<String, String> values = new java.util.HashMap<>(given);
        values.putIfAbsent("frame.proxy.count", "0");
        return new Binder(new MapConfigurationPropertySource(values))
                .bind("frame", Bindable.of(FrameProperties.class)).get();
    }

    @Test
    void productionDefaultsAreTheSafeOnes() {
        FrameProperties properties = bind(Map.of("frame.jwt.secret", SECRET));

        assertThat(properties.roles()).isEmpty();
        assertThat(properties.security().httpsRedirect()).isTrue();
        assertThat(properties.security().hstsSeconds()).isEqualTo(31536000);
        assertThat(properties.security().hstsPreload()).isFalse();
    }

    @Test
    void productionLimitsMatchTheDjangoFrame() {
        FrameProperties properties = bind(Map.of("frame.jwt.secret", SECRET));

        assertThat(properties.rateLimits().anon()).isEqualTo("30/min");
        assertThat(properties.rateLimits().user()).isEqualTo("1000/hour");
        assertThat(properties.rateLimits().login()).isEqualTo("5/min");
        assertThat(properties.paging().noPageMaxRows()).isEqualTo(1000);
    }

    @Test
    void aMissingProxyCountStopsTheServer() {
        Map<String, String> values = Map.of("frame.jwt.secret", SECRET);

        assertThatThrownBy(() -> new Binder(new MapConfigurationPropertySource(values))
                .bind("frame", Bindable.of(FrameProperties.class)).get())
                .hasStackTraceContaining("FRAME_PROXY_COUNT");
        assertThatThrownBy(() -> bind(Map.of("frame.jwt.secret", SECRET, "frame.proxy.count", "-1")))
                .hasStackTraceContaining("0 ~ 10");
    }

    @Test
    void aBadRateStopsTheServer() {
        assertThatThrownBy(() -> bind(Map.of("frame.jwt.secret", SECRET, "frame.rate-limits.login", "5/minute")))
                .hasStackTraceContaining("frame.rate-limits");
    }

    @Test
    void theProductionFileTakesTheProxyCountFromTheEnvironment() throws IOException {
        assertThat(Files.readString(Path.of("src/main/resources/application.yml"))).contains("${FRAME_PROXY_COUNT}");
    }

    @Test
    void aMissingSigningKeyStopsTheServer() {
        assertThatThrownBy(() -> bind(Map.of("frame.jwt.access-ttl", "5m"))).hasRootCauseMessage("frame.jwt.secret 은 32자 이상이어야 합니다(환경변수 JWT_SECRET)");
    }

    @Test
    void aShortSigningKeyStopsTheServer() {
        assertThatThrownBy(() -> bind(Map.of("frame.jwt.secret", "short"))).hasStackTraceContaining("32자 이상");
    }

    @Test
    void aBadRoleCodeStopsTheServer() {
        assertThatThrownBy(() -> bind(Map.of("frame.jwt.secret", SECRET, "frame.roles.Role-A", "가")))
                .hasStackTraceContaining("역할 코드");
        assertThatThrownBy(() -> bind(Map.of("frame.jwt.secret", SECRET, "frame.roles.all", "전체")))
                .hasStackTraceContaining("「all」");
    }

    @Test
    void theProductionFileReadsSecretsOnlyFromTheEnvironment() throws IOException {
        String yml = Files.readString(Path.of("src/main/resources/application.yml"));

        assertThat(yml).contains("${JWT_SECRET}", "${DB_PASSWORD}");
        assertThat(Pattern.compile("(?m)^\\s*(password|secret):\\s*[^$\\s]").matcher(yml).find()).isFalse();
    }

    private static final Pattern PRIVATE_IP = Pattern.compile(
            "\\b(?:10\\.\\d{1,3}|172\\.(?:1[6-9]|2\\d|3[01])|192\\.168)\\.\\d{1,3}\\.\\d{1,3}\\b");
    private static final Pattern ACCOUNT_ID = Pattern.compile("(?<!\\d)\\d{12}(?!\\d)");
    private static final Set<String> SKIPPED_DIRS = Set.of("target", ".git", ".idea");

    @Test
    void theRepositoryHoldsNoInternalValues() throws IOException {
        try (Stream<Path> files = Files.walk(Path.of("."))) {
            List<String> found = files
                    .filter(p -> p.getNameCount() < 2 || !SKIPPED_DIRS.contains(p.getName(1).toString()))
                    .filter(Files::isRegularFile)
                    .filter(p -> !p.getFileName().toString().equals(".env"))
                    .filter(p -> p.toString().matches(".*\\.(java|yml|yaml|properties|sql|xml|md|example)$"))
                    .flatMap(p -> {
                        try {
                            String text = Files.readString(p);
                            return Stream.of(PRIVATE_IP, ACCOUNT_ID).filter(rx -> rx.matcher(text).find()).map(rx -> p + ": " + rx.pattern().substring(0, 12));
                        } catch (IOException e) {
                            throw new IllegalStateException(p + " 를 읽지 못했습니다", e);
                        }
                    })
                    .toList();
            assertThat(found).isEmpty();
        }
    }

    @Nested
    @SpringBootTest
    @AutoConfigureMockMvc
    @Transactional
    class Headers {

        @Autowired
        MockMvc mvc;
        @Autowired
        TestAccounts accounts;

        @Test
        void secureResponsesCarryHstsAndFrameDeny() throws Exception {
            mvc.perform(get("/guard/role-a").secure(true)
                            .header(HttpHeaders.AUTHORIZATION, accounts.bearerFor("h1", Tier.USER, "role_a")))
                    .andExpect(status().isOk())
                    .andExpect(header().string("Strict-Transport-Security", "max-age=31536000 ; includeSubDomains"))
                    .andExpect(header().string("X-Frame-Options", "DENY"))
                    .andExpect(header().string("X-Content-Type-Options", "nosniff"));
        }
    }

    @Nested
    @SpringBootTest(properties = "frame.security.https-redirect=true")
    @AutoConfigureMockMvc
    class Redirect {

        @Autowired
        MockMvc mvc;

        @Test
        void plainHttpIsSentToHttps() throws Exception {
            mvc.perform(get("/probe/one"))
                    .andExpect(status().is3xxRedirection())
                    .andExpect(header().string("Location", org.hamcrest.Matchers.startsWith("https://")));
        }
    }

    @Nested
    @SpringBootTest
    @AutoConfigureMockMvc
    @Transactional
    class SchemaDocs {

        @Autowired
        MockMvc mvc;
        @Autowired
        TestAccounts accounts;

        @Test
        void anonymousCallersGetNoSchemaOrDocs() throws Exception {
            mvc.perform(get("/schema")).andExpect(status().isUnauthorized());
            mvc.perform(get("/docs")).andExpect(status().isUnauthorized());
        }

        @Test
        void aLoggedInUserReadsTheSchema() throws Exception {
            mvc.perform(get("/schema").header(HttpHeaders.AUTHORIZATION, accounts.bearerFor("s1", Tier.USER, null)))
                    .andExpect(status().isOk());
        }
    }
}
