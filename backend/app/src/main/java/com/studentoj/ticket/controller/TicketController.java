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
import org.springframework.http.HttpHeaders;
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
@RequestMapping("/api")
public class TicketController {
    private final TicketService service;

    public TicketController(TicketService service) { this.service = service; }

    @GetMapping("/tickets")
    @RequireRole(Role.STUDENT)
    public TicketPageResponse studentList(@RequestParam(defaultValue = "1") int page, @RequestParam(defaultValue = "20") int size) {
        return service.studentPage(AuthContext.userId(), page, size);
    }

    @PostMapping(value = "/tickets", consumes = MediaType.MULTIPART_FORM_DATA_VALUE)
    @RequireRole(Role.STUDENT)
    public TicketResponse create(@RequestParam String title,
                                 @RequestParam(required = false) String severity,
                                 @RequestParam String content,
                                 @RequestParam(value = "screenshots", required = false) List<MultipartFile> screenshots,
                                 @RequestParam(value = "screenshot", required = false) MultipartFile screenshot,
                                 @RequestParam(value = "file", required = false) MultipartFile file) {
        List<MultipartFile> files = new ArrayList<>();
        if (screenshots != null) files.addAll(screenshots);
        if (screenshot != null && !screenshot.isEmpty()) files.add(screenshot);
        if (file != null && !file.isEmpty()) files.add(file);
        return service.create(AuthContext.userId(), title, severity, content, files);
    }

    @GetMapping("/tickets/{id}")
    @RequireRole(Role.STUDENT)
    public TicketResponse studentDetail(@PathVariable Long id) { return service.detailForStudent(AuthContext.userId(), id); }

    @GetMapping("/tickets/{ticketId}/attachments/{attachmentId}")
    @RequireRole(Role.STUDENT)
    public ResponseEntity<Resource> studentAttachment(@PathVariable Long ticketId, @PathVariable Long attachmentId) {
        return attachment(ticketId, attachmentId, false);
    }

    @GetMapping("/teacher/tickets")
    @RequireRole(Role.TEACHER)
    public TicketPageResponse teacherList(@RequestParam(defaultValue = "1") int page,
                                          @RequestParam(defaultValue = "20") int size,
                                          @RequestParam(required = false) String status,
                                          @RequestParam(required = false) String severity,
                                          @RequestParam(required = false) String studentStatus,
                                          @RequestParam(required = false) String groupName,
                                          @RequestParam(required = false) String keyword) {
        return service.teacherPage(page, size, status, severity, studentStatus, groupName, keyword);
    }

    @GetMapping("/teacher/tickets/{id}")
    @RequireRole(Role.TEACHER)
    public TicketResponse teacherDetail(@PathVariable Long id) { return service.detailForTeacher(id); }

    @PutMapping("/teacher/tickets/{id}")
    @RequireRole(Role.TEACHER)
    public TicketResponse updateTicket(@PathVariable Long id, @RequestBody TicketUpdateRequest request) {
        return service.updateTicket(id, AuthContext.userId(), request == null ? null : request.title(),
                request == null ? null : request.content(), request == null ? null : request.severity());
    }

    @PutMapping("/teacher/tickets/{id}/status")
    @RequireRole(Role.TEACHER)
    public TicketResponse updateStatus(@PathVariable Long id, @RequestBody TicketStatusUpdateRequest request) {
        return service.updateStatus(id, AuthContext.userId(), request == null ? null : request.status(), request == null ? null : request.handlingDescription());
    }

    @PutMapping("/teacher/tickets/{id}/process")
    @RequireRole(Role.TEACHER)
    public TicketResponse process(@PathVariable Long id, @RequestBody TicketStatusUpdateRequest request) {
        return updateStatus(id, request);
    }

    @PutMapping("/teacher/tickets/{id}/description")
    @RequireRole(Role.TEACHER)
    public TicketResponse updateDescription(@PathVariable Long id, @RequestBody TicketDescriptionUpdateRequest request) {
        return service.updateDescription(id, AuthContext.userId(), request == null ? null : request.content());
    }

    @GetMapping("/teacher/tickets/{ticketId}/attachments/{attachmentId}")
    @RequireRole(Role.TEACHER)
    public ResponseEntity<Resource> teacherAttachment(@PathVariable Long ticketId, @PathVariable Long attachmentId) {
        return attachment(ticketId, attachmentId, true);
    }

    private ResponseEntity<Resource> attachment(Long ticketId, Long attachmentId, boolean teacher) {
        TicketAttachmentDownload download = service.downloadAttachment(AuthContext.userId(), teacher, ticketId, attachmentId);
        MediaType type;
        try { type = MediaType.parseMediaType(download.contentType()); } catch (Exception ignored) { type = MediaType.APPLICATION_OCTET_STREAM; }
        return ResponseEntity.ok().contentType(type).header(HttpHeaders.CONTENT_DISPOSITION,
                ContentDisposition.attachment().filename(download.filename(), StandardCharsets.UTF_8).build().toString()).body(download.resource());
    }
}
