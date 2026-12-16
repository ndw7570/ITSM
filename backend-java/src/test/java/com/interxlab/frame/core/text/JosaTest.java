package com.interxlab.frame.core.text;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.List;
import java.util.stream.Stream;

import org.junit.jupiter.api.Test;

class JosaTest {

    @Test
    void aFinalConsonantIsFound() {
        for (String word : List.of("직원", "팀장", "발령", "그룹", "책")) {
            assertThat(Josa.hasBatchim(word)).as(word).isTrue();
        }
    }

    @Test
    void anOpenSyllableHasNone() {
        for (String word : List.of("대상자", "파트", "회사", "휴가")) {
            assertThat(Josa.hasBatchim(word)).as(word).isFalse();
        }
    }

    @Test
    void digitsAreReadAsKorean() {
        assertThat(Josa.hasBatchim("발령 1")).isTrue();
        assertThat(Josa.hasBatchim("발령 2")).isFalse();
    }

    @Test
    void otherLettersFallBackToNone() {
        assertThat(Josa.hasBatchim("HR")).isFalse();
        assertThat(Josa.hasBatchim("")).isFalse();
    }

    @Test
    void itPicksByTheLastLetter() {
        assertThat(Josa.of("직원", "이/가")).isEqualTo("이");
        assertThat(Josa.of("대상자", "이/가")).isEqualTo("가");
        assertThat(Josa.of("발령", "을/를")).isEqualTo("을");
        assertThat(Josa.of("파트", "을/를")).isEqualTo("를");
        assertThat(Josa.of("소속 직원 3명", "이/가")).isEqualTo("이");
    }

    @Test
    void rieulTakesRo() {
        assertThat(Josa.of("서울", "으로/로")).isEqualTo("로");
        assertThat(Josa.of("7", "으로/로")).isEqualTo("로");
        assertThat(Josa.of("집", "으로/로")).isEqualTo("으로");
        assertThat(Josa.of("바다", "으로/로")).isEqualTo("로");
    }

    @Test
    void aBadPairIsRefused() {
        assertThatThrownBy(() -> Josa.of("집", "으로")).isInstanceOf(IllegalArgumentException.class);
    }

    @Test
    void noSourceKeepsTheBracketForm() throws IOException {
        try (Stream<Path> files = Files.walk(Path.of("src/main"))) {
            List<String> bad = files.filter(Files::isRegularFile)
                    .filter(p -> !p.endsWith("Josa.java"))
                    .flatMap(p -> {
                        try {
                            String text = Files.readString(p);
                            return Stream.of("이(가)", "을(를)", "은(는)", "과(와)").filter(text::contains).map(f -> p + ": " + f);
                        } catch (IOException e) {
                            throw new IllegalStateException(p + " 를 읽지 못했습니다", e);
                        }
                    })
                    .toList();
            assertThat(bad).as("조사를 괄호로 적은 자리").isEmpty();
        }
    }
}
