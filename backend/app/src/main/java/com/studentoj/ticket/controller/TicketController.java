/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  org.springframework.core.io.Resource
 *  org.springframework.http.ContentDisposition
 *  org.springframework.http.MediaType
 *  org.springframework.http.ResponseEntity
 *  org.springframework.http.ResponseEntity$BodyBuilder
 *  org.springframework.web.bind.annotation.GetMapping
 *  org.springframework.web.bind.annotation.PathVariable
 *  org.springframework.web.bind.annotation.PostMapping
 *  org.springframework.web.bind.annotation.PutMapping
 *  org.springframework.web.bind.annotation.RequestBody
 *  org.springframework.web.bind.annotation.RequestMapping
 *  org.springframework.web.bind.annotation.RequestParam
 *  org.springframework.web.bind.annotation.RestController
 *  org.springframework.web.multipart.MultipartFile
 */
package com.studentoj.ticket.controller;

import com.studentoj.common.auth.AuthContext;
import com.studentoj.common.auth.RequireRole;
import com.studentoj.common.auth.Role;
import com.studentoj.ticket.dto.TicketAttachmentDownload;
import com.studentoj.ticket.dto.TicketDescriptionUpdateRequest;
import com.studentoj.ticket.dto.TicketPageResponse;
import com.studentoj.ticket.dto.TicketResponse;
import com.studentoj.ticket.dto.TicketStatusUpdateRequest;
import com.studentoj.ticket.dto.TicketUpdateRequest;
import com.studentoj.ticket.service.TicketService;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.List;
import org.springframework.core.io.Resource;
import org.springframework.http.ContentDisposition;
import org.springframework.http.MediaType;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.PutMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;
import org.springframework.web.multipart.MultipartFile;

@RestController
@RequestMapping(value={"/api"})
public class TicketController {
    private final TicketService service;

    public TicketController(TicketService service) {
        this.service = service;
    }

    @GetMapping(value={"/tickets"})
    @RequireRole(value={Role.STUDENT})
    public TicketPageResponse studentList(@RequestParam(defaultValue="1") int page, @RequestParam(defaultValue="20") int size) {
        return this.service.studentPage(AuthContext.userId(), page, size);
    }

    @PostMapping(value={"/tickets"}, consumes={"multipart/form-data"})
    @RequireRole(value={Role.STUDENT})
    public TicketResponse create(@RequestParam String title, @RequestParam(required=false) String severity, @RequestParam String content, @RequestParam(value="screenshots", required=false) List<MultipartFile> screenshots, @RequestParam(value="screenshot", required=false) MultipartFile screenshot, @RequestParam(value="file", required=false) MultipartFile file) {
        ArrayList<MultipartFile> files = new ArrayList<MultipartFile>();
        if (screenshots != null) {
            files.addAll(screenshots);
        }
        if (screenshot != null && !screenshot.isEmpty()) {
            files.add(screenshot);
        }
        if (file != null && !file.isEmpty()) {
            files.add(file);
        }
        return this.service.create(AuthContext.userId(), title, severity, content, files);
    }

    @GetMapping(value={"/tickets/{id}"})
    @RequireRole(value={Role.STUDENT})
    public TicketResponse studentDetail(@PathVariable Long id) {
        return this.service.detailForStudent(AuthContext.userId(), id);
    }

    @GetMapping(value={"/tickets/{ticketId}/attachments/{attachmentId}"})
    @RequireRole(value={Role.STUDENT})
    public ResponseEntity<Resource> studentAttachment(@PathVariable Long ticketId, @PathVariable Long attachmentId) {
        return this.attachment(ticketId, attachmentId, false);
    }

    @GetMapping(value={"/teacher/tickets"})
    @RequireRole(value={Role.TEACHER})
    public TicketPageResponse teacherList(@RequestParam(defaultValue="1") int page, @RequestParam(defaultValue="20") int size, @RequestParam(required=false) String status, @RequestParam(required=false) String severity, @RequestParam(required=false) String studentStatus, @RequestParam(required=false) String groupName, @RequestParam(required=false) String keyword) {
        return this.service.teacherPage(page, size, status, severity, studentStatus, groupName, keyword);
    }

    @GetMapping(value={"/teacher/tickets/{id}"})
    @RequireRole(value={Role.TEACHER})
    public TicketResponse teacherDetail(@PathVariable Long id) {
        return this.service.detailForTeacher(id);
    }

    @PutMapping(value={"/teacher/tickets/{id}"})
    @RequireRole(value={Role.TEACHER})
    public TicketResponse updateTicket(@PathVariable Long id, @RequestBody TicketUpdateRequest request) {
        return this.service.updateTicket(id, AuthContext.userId(), request == null ? null : request.title(), request == null ? null : request.content(), request == null ? null : request.severity());
    }

    @PutMapping(value={"/teacher/tickets/{id}/status"})
    @RequireRole(value={Role.TEACHER})
    public TicketResponse updateStatus(@PathVariable Long id, @RequestBody TicketStatusUpdateRequest request) {
        return this.service.updateStatus(id, AuthContext.userId(), request == null ? null : request.status(), request == null ? null : request.handlingDescription());
    }

    @PutMapping(value={"/teacher/tickets/{id}/process"})
    @RequireRole(value={Role.TEACHER})
    public TicketResponse process(@PathVariable Long id, @RequestBody TicketStatusUpdateRequest request) {
        return this.updateStatus(id, request);
    }

    @PutMapping(value={"/teacher/tickets/{id}/description"})
    @RequireRole(value={Role.TEACHER})
    public TicketResponse updateDescription(@PathVariable Long id, @RequestBody TicketDescriptionUpdateRequest request) {
        return this.service.updateDescription(id, AuthContext.userId(), request == null ? null : request.content());
    }

    @GetMapping(value={"/teacher/tickets/{ticketId}/attachments/{attachmentId}"})
    @RequireRole(value={Role.TEACHER})
    public ResponseEntity<Resource> teacherAttachment(@PathVariable Long ticketId, @PathVariable Long attachmentId) {
        return this.attachment(ticketId, attachmentId, true);
    }

    private ResponseEntity<Resource> attachment(Long ticketId, Long attachmentId, boolean teacher) {
        MediaType type;
        TicketAttachmentDownload download = this.service.downloadAttachment(AuthContext.userId(), teacher, ticketId, attachmentId);
        try {
            type = MediaType.parseMediaType((String)download.contentType());
        }
        catch (Exception ignored) {
            type = MediaType.APPLICATION_OCTET_STREAM;
        }
        return ((ResponseEntity.BodyBuilder)ResponseEntity.ok().contentType(type).header("Content-Disposition", new String[]{ContentDisposition.attachment().filename(download.filename(), StandardCharsets.UTF_8).build().toString()})).body(download.resource());
    }
}

