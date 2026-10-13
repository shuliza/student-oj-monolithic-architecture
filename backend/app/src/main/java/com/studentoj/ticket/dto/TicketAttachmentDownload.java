package com.studentoj.ticket.dto;

import org.springframework.core.io.Resource;

public record TicketAttachmentDownload(Resource resource, String filename, String contentType) {
}
