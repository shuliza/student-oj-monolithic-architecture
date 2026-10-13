package com.studentoj.ticket.dto;

import java.time.LocalDateTime;

public record TicketAttachmentResponse(
        Long id,
        String originalName,
        String contentType,
        Long fileSize,
        LocalDateTime createdAt,
        String downloadUrl) {
}
