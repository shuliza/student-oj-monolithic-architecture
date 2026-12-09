/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  org.springframework.beans.factory.annotation.Value
 *  org.springframework.stereotype.Component
 */
package com.studentoj.problem.service;

import java.time.Duration;
import java.time.Instant;
import java.util.concurrent.ConcurrentHashMap;
import java.util.concurrent.ConcurrentMap;
import java.util.concurrent.atomic.AtomicLong;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Component;

@Component
public class RunRateLimiter {
    private final ConcurrentMap<Long, AtomicLong> lastRunAt = new ConcurrentHashMap<Long, AtomicLong>();
    @Value(value="${studentoj.submission.run-min-interval-ms:2500}")
    private long minIntervalMs;

    public boolean tryAcquire(Long userId) {
        long previous;
        if (userId == null || userId <= 0L || this.minIntervalMs <= 0L) {
            return true;
        }
        long now = Instant.now().toEpochMilli();
        AtomicLong slot = this.lastRunAt.computeIfAbsent(userId, ignored -> new AtomicLong(0L));
        do {
            if (now - (previous = slot.get()) >= this.minIntervalMs) continue;
            return false;
        } while (!slot.compareAndSet(previous, now));
        return true;
    }

    public Duration retryAfter(Long userId) {
        AtomicLong slot;
        AtomicLong atomicLong = slot = userId == null ? null : (AtomicLong)this.lastRunAt.get(userId);
        if (slot == null) {
            return Duration.ZERO;
        }
        long elapsed = Instant.now().toEpochMilli() - slot.get();
        long remaining = Math.max(0L, this.minIntervalMs - elapsed);
        return Duration.ofMillis(remaining);
    }
}

