package com.studentoj.ticket.dto;

import java.time.LocalDateTime;
import java.util.List;

public record TicketResponse(
        Long id,
        Long studentId,
        String studentName,
        String studentUsername,
        String studentNo,
        String groupName,
        String studentStatus,
        String title,
        String severity,
        String content,
        String originalContent,
        String status,
        Long handlerId,
        String handlerName,
        String handlingDescription,
        LocalDateTime createdAt,
        LocalDateTime updatedAt,
        LocalDateTime closedAt,
        List<TicketAttachmentResponse> attachments,
        List<TicketHistoryResponse> history,
        List<TicketEditResponse> edits) {
}
