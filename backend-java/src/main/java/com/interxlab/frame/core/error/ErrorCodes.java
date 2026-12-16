package com.interxlab.frame.core.error;

import java.util.Collection;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Optional;

import org.springframework.stereotype.Component;

@Component
public class ErrorCodes {

    private final Map<String, ErrorCode> byName = new LinkedHashMap<>();

    public ErrorCodes(List<ErrorCodeSource> sources) {
        sources.forEach(source -> source.codes().forEach(this::add));
    }

    private void add(ErrorCode code) {
        if (code.number() / 100 != code.status()) {
            throw new IllegalStateException(code.name() + ": 숫자 " + code.number() + " 의 앞 세 자리가 HTTP " + code.status() + " 와 다릅니다");
        }
        if (byName.containsKey(code.name())) {
            throw new IllegalStateException(code.name() + ": 이미 있는 코드 이름입니다");
        }
        Optional<ErrorCode> clash = byName.values().stream().filter(c -> c.number() == code.number()).findFirst();
        if (clash.isPresent()) {
            throw new IllegalStateException(code.name() + ": 숫자 " + code.number() + " 를 " + clash.get().name() + " 가 이미 씁니다");
        }
        byName.put(code.name(), code);
    }

    public ErrorCode get(String name) {
        ErrorCode code = byName.get(name);
        if (code == null) {
            throw new IllegalArgumentException(name + ": 표에 없는 에러 코드입니다");
        }
        return code;
    }

    public Collection<ErrorCode> all() {
        return byName.values();
    }
}
