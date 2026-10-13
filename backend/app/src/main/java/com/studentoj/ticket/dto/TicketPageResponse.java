package com.studentoj.ticket.dto;

import java.util.List;

public record TicketPageResponse(List<TicketResponse> items, long total, int page, int size) {
}
