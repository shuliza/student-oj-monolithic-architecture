/*
 * Decompiled with CFR 0.152.
 */
package com.studentoj.notification.dto;

import java.time.LocalDateTime;

public record NotificationResponse(Long id, String title, String content, String link, LocalDateTime publishAt, String status, LocalDateTime createdAt, boolean read) {
}

