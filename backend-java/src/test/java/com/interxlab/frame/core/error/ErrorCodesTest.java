package com.interxlab.frame.core.error;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;

import java.util.List;

import org.junit.jupiter.api.Test;

class ErrorCodesTest {

    private static ErrorCodeSource source(ErrorCode... codes) {
        return () -> List.of(codes);
    }

    @Test
    void theCoreTableIsConsistent() {
        ErrorCodes codes = new ErrorCodes(List.of(new CoreCodes()));

        assertThat(codes.all()).hasSize(21);
        assertThat(codes.all()).allMatch(c -> c.number() / 100 == c.status());
    }

    @Test
    void aNumberMustStartWithItsStatus() {
        assertThatThrownBy(() -> new ErrorCodes(List.of(source(new ErrorCode("X", 40001, 409, "x")))))
                .hasMessageContaining("HTTP 409");
    }

    @Test
    void namesAreUnique() {
        assertThatThrownBy(() -> new ErrorCodes(List.of(new CoreCodes(), source(new ErrorCode("IN_USE", 40999, 409, "x")))))
                .hasMessageContaining("이미 있는 코드 이름");
    }

    @Test
    void numbersAreUnique() {
        assertThatThrownBy(() -> new ErrorCodes(List.of(new CoreCodes(), source(new ErrorCode("MINE", 40902, 409, "x")))))
                .hasMessageContaining("IN_USE 가 이미 씁니다");
    }

    @Test
    void domainsAddRowsBySource() {
        ErrorCodes codes = new ErrorCodes(List.of(new CoreCodes(), source(new ErrorCode("TICKET_CLOSED", 40910, 409, "닫힘"))));

        assertThat(codes.get("TICKET_CLOSED").number()).isEqualTo(40910);
    }
}
