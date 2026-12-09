/*
 * Decompiled with CFR 0.152.
 */
package com.studentoj.ticket.dto;

import com.studentoj.ticket.dto.TicketResponse;
import java.util.List;

public record TicketPageResponse(List<TicketResponse> items, long total, int page, int size) {
}

