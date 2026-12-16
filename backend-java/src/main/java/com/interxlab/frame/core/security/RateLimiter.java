package com.interxlab.frame.core.security;

import java.time.Clock;
import java.time.Duration;
import java.util.ArrayDeque;
import java.util.Deque;
import java.util.Map;
import java.util.OptionalLong;
import java.util.concurrent.ConcurrentHashMap;

import org.springframework.stereotype.Component;

import com.interxlab.frame.config.FrameProperties.Rate;

@Component
public class RateLimiter {

    private static final int SWEEP_AT = 50_000;
    private static final Duration LONGEST = Duration.ofDays(1);

    private final Map<String, Deque<Long>> history = new ConcurrentHashMap<>();
    private final Clock clock;

    public RateLimiter() {
        this(Clock.systemUTC());
    }

    RateLimiter(Clock clock) {
        this.clock = clock;
    }

    public OptionalLong waitSeconds(String key, Rate rate) {
        long now = clock.millis();
        long window = rate.period().toMillis();
        Deque<Long> hits = history.computeIfAbsent(key, k -> new ArrayDeque<>());
        synchronized (hits) {
            while (!hits.isEmpty() && hits.peekFirst() <= now - window) {
                hits.pollFirst();
            }
            if (hits.size() >= rate.count()) {
                long freeAt = hits.peekFirst() + window;
                return OptionalLong.of(Math.max(1, (freeAt - now + 999) / 1000));
            }
            hits.addLast(now);
        }
        if (history.size() > SWEEP_AT) {
            sweep(now);
        }
        return OptionalLong.empty();
    }

    private void sweep(long now) {
        history.entrySet().removeIf(entry -> {
            synchronized (entry.getValue()) {
                Long last = entry.getValue().peekLast();
                return last == null || last <= now - LONGEST.toMillis();
            }
        });
    }
}
