/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  org.springframework.core.io.Resource
 */
package com.studentoj.ticket.dto;

import org.springframework.core.io.Resource;

public record TicketAttachmentDownload(Resource resource, String filename, String contentType) {
}

