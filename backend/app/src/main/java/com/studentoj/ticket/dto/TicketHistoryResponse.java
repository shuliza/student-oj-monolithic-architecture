/*
 * Decompiled with CFR 0.152.
 */
package com.studentoj.ticket.dto;

import java.time.LocalDateTime;

public record TicketHistoryResponse(Long id, String fromStatus, String toStatus, Long changedBy, String changedByName, String note, LocalDateTime createdAt) {
}

