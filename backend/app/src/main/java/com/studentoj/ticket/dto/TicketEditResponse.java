package com.studentoj.ticket.dto;

import java.time.LocalDateTime;

public record TicketEditResponse(
        Long id,
        Long changedBy,
        String oldTitle,
        String newTitle,
        String oldSeverity,
        String newSeverity,
        String oldContent,
        String newContent,
        LocalDateTime createdAt) {
}
