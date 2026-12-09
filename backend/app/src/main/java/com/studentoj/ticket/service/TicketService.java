/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  org.springframework.beans.factory.annotation.Autowired
 *  org.springframework.beans.factory.annotation.Value
 *  org.springframework.core.io.FileSystemResource
 *  org.springframework.core.io.Resource
 *  org.springframework.http.HttpStatus
 *  org.springframework.http.HttpStatusCode
 *  org.springframework.stereotype.Service
 *  org.springframework.transaction.annotation.Transactional
 *  org.springframework.transaction.support.TransactionSynchronization
 *  org.springframework.transaction.support.TransactionSynchronizationManager
 *  org.springframework.util.StringUtils
 *  org.springframework.web.multipart.MultipartFile
 *  org.springframework.web.server.ResponseStatusException
 */
package com.studentoj.ticket.service;

import com.studentoj.notification.service.NotificationService;
import com.studentoj.ticket.dto.TicketAttachmentDownload;
import com.studentoj.ticket.dto.TicketAttachmentResponse;
import com.studentoj.ticket.dto.TicketEditResponse;
import com.studentoj.ticket.dto.TicketHistoryResponse;
import com.studentoj.ticket.dto.TicketPageResponse;
import com.studentoj.ticket.dto.TicketResponse;
import com.studentoj.ticket.entity.TicketAttachmentEntity;
import com.studentoj.ticket.entity.TicketEntity;
import com.studentoj.ticket.mapper.TicketMapper;
import java.io.IOException;
import java.io.InputStream;
import java.nio.file.CopyOption;
import java.nio.file.Files;
import java.nio.file.LinkOption;
import java.nio.file.Path;
import java.nio.file.attribute.FileAttribute;
import java.sql.Timestamp;
import java.time.LocalDateTime;
import java.util.ArrayList;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.UUID;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.core.io.FileSystemResource;
import org.springframework.core.io.Resource;
import org.springframework.http.HttpStatus;
import org.springframework.http.HttpStatusCode;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.transaction.support.TransactionSynchronization;
import org.springframework.transaction.support.TransactionSynchronizationManager;
import org.springframework.util.StringUtils;
import org.springframework.web.multipart.MultipartFile;
import org.springframework.web.server.ResponseStatusException;

@Service
public class TicketService {
    public static final String UNREVIEWED = "UNREVIEWED";
    public static final String IN_PROGRESS = "IN_PROGRESS";
    public static final String PLANNED = "PLANNED";
    public static final String REJECTED = "REJECTED";
    public static final String RESOLVED = "RESOLVED";
    private static final List<String> STATUSES = List.of("UNREVIEWED", "IN_PROGRESS", "PLANNED", "REJECTED", "RESOLVED");
    private static final List<String> SEVERITIES = List.of("SEVERE", "MODERATE", "SUGGESTION");
    private static final long MAX_FILE_SIZE = 0xA00000L;
    private static final long MAX_TOTAL_SIZE = 0x1E00000L;
    private static final int MAX_ATTACHMENTS = 5;
    private static final int MAX_TITLE_LENGTH = 200;
    private static final int MAX_CONTENT_LENGTH = 100000;
    private static final List<String> IMAGE_TYPES = List.of("image/png", "image/jpeg", "image/gif", "image/webp", "image/bmp");
    private final TicketMapper mapper;
    private final Path uploadRoot;
    private final NotificationService notifications;

    @Autowired
    public TicketService(TicketMapper mapper, NotificationService notifications, @Value(value="${studentoj.ticket.upload-dir:${STUDENTOJ_TICKET_UPLOAD_DIR:/app/data/tickets}}") String uploadDir) {
        this(mapper, uploadDir, notifications);
    }

    public TicketService(TicketMapper mapper, String uploadDir) {
        this(mapper, uploadDir, null);
    }

    public TicketService(TicketMapper mapper, String uploadDir, NotificationService notifications) {
        this.mapper = mapper;
        this.uploadRoot = Path.of(uploadDir, new String[0]).toAbsolutePath().normalize();
        this.notifications = notifications;
    }

    @Transactional
    public TicketResponse create(Long studentId, String title, String severity, String content, List<MultipartFile> files) {
        String safeTitle = this.requiredText(title, "\u5de5\u5355\u6807\u9898\u4e0d\u80fd\u4e3a\u7a7a", 200);
        String safeContent = this.requiredContent(content);
        String safeSeverity = this.normalizeSeverity(severity);
        List<MultipartFile> attachments = files == null ? List.of() : files.stream().filter(f -> f != null && !f.isEmpty()).toList();
        this.validateFiles(attachments);
        TicketEntity ticket = new TicketEntity();
        ticket.setStudentId(studentId);
        ticket.setTitle(safeTitle);
        ticket.setSeverity(safeSeverity);
        ticket.setContent(safeContent);
        ticket.setOriginalContent(safeContent);
        ticket.setStatus(UNREVIEWED);
        this.mapper.insert(ticket);
        this.mapper.insertHistory(ticket.getId(), null, UNREVIEWED, studentId, "\u5b66\u751f\u63d0\u4ea4\u5de5\u5355");
        this.saveFiles(ticket.getId(), attachments);
        return this.detailForStudent(studentId, ticket.getId());
    }

    public TicketPageResponse studentPage(Long studentId, int requestedPage, int requestedSize) {
        int offset;
        int page = Math.max(1, requestedPage);
        int size = Math.min(50, Math.max(1, requestedSize));
        long total = this.mapper.countByStudent(studentId);
        List<TicketResponse> items = total <= (long)(offset = (page - 1) * size) ? List.of() : this.mapper.selectByStudent(studentId, size, offset).stream().map(row -> this.fromRow((Map<String, Object>)row, false, false)).toList();
        return new TicketPageResponse(items, total, page, size);
    }

    public TicketPageResponse teacherPage(int requestedPage, int requestedSize, String status, String severity, String studentStatus, String groupName, String keyword) {
        int page = Math.max(1, requestedPage);
        int size = Math.min(100, Math.max(1, requestedSize));
        String normalizedStatus = this.normalizeOptionalStatus(status);
        String normalizedSeverity = this.normalizeOptionalSeverity(severity);
        String normalizedStudentStatus = this.normalizeStudentStatus(studentStatus);
        String normalizedGroup = groupName == null || groupName.isBlank() ? null : groupName.trim();
        String safeKeyword = keyword == null ? "" : keyword.trim();
        long total = this.mapper.countForTeacher(normalizedStatus, normalizedSeverity, normalizedStudentStatus, normalizedGroup, safeKeyword);
        int offset = (page - 1) * size;
        List<TicketResponse> items = total <= (long)offset ? List.of() : this.mapper.selectForTeacher(normalizedStatus, normalizedSeverity, normalizedStudentStatus, normalizedGroup, safeKeyword, size, offset).stream().map(row -> this.fromRow((Map<String, Object>)row, false, true)).toList();
        return new TicketPageResponse(items, total, page, size);
    }

    public TicketResponse detailForStudent(Long studentId, Long id) {
        TicketEntity ticket = this.mapper.selectById(id);
        if (ticket == null || !studentId.equals(ticket.getStudentId())) {
            throw this.notFound();
        }
        return this.detail(id, false);
    }

    public TicketResponse detailForTeacher(Long id) {
        if (this.mapper.selectById(id) == null) {
            throw this.notFound();
        }
        return this.detail(id, true);
    }

    @Transactional
    public TicketResponse updateStatus(Long id, Long handlerId, String status, String handlingDescription) {
        TicketEntity existing = this.mapper.selectById(id);
        if (existing == null) {
            throw this.notFound();
        }
        String nextStatus = this.normalizeStatus(status);
        String note = handlingDescription == null ? "" : handlingDescription;
        if (note.length() > 100000) {
            throw this.bad("\u5904\u7406\u8bf4\u660e\u4e0d\u80fd\u8d85\u8fc7100000\u4e2a\u5b57\u7b26");
        }
        if (!existing.getStatus().equals(nextStatus) && !this.allowedTransition(existing.getStatus(), nextStatus)) {
            throw this.bad("\u4e0d\u5141\u8bb8\u4ece\u5f53\u524d\u5de5\u5355\u72b6\u6001\u6d41\u8f6c\u5230\u76ee\u6807\u72b6\u6001");
        }
        boolean changed = !nextStatus.equals(existing.getStatus()) || !note.equals(existing.getHandlingDescription() == null ? "" : existing.getHandlingDescription());
        LocalDateTime closedAt = REJECTED.equals(nextStatus) || RESOLVED.equals(nextStatus) ? (existing.getClosedAt() == null ? LocalDateTime.now() : existing.getClosedAt()) : null;
        this.mapper.updateStatus(id, nextStatus, handlerId, note, closedAt);
        if (changed) {
            this.mapper.insertHistory(id, existing.getStatus(), nextStatus, handlerId, note);
            if (!existing.getStatus().equals(nextStatus) && (REJECTED.equals(nextStatus) || RESOLVED.equals(nextStatus)) && this.notifications != null) {
                this.notifications.createTicketStatusNotification(existing.getStudentId(), id, nextStatus, handlerId);
            }
        }
        return this.detailForTeacher(id);
    }

    @Transactional
    public TicketResponse updateDescription(Long id, Long handlerId, String content) {
        TicketEntity existing = this.mapper.selectById(id);
        if (existing == null) {
            throw this.notFound();
        }
        return this.updateTicket(id, handlerId, existing.getTitle(), content, existing.getSeverity());
    }

    @Transactional
    public TicketResponse updateTicket(Long id, Long handlerId, String title, String content, String severity) {
        boolean changed;
        TicketEntity existing = this.mapper.selectById(id);
        if (existing == null) {
            throw this.notFound();
        }
        String nextTitle = title == null ? existing.getTitle() : this.requiredText(title, "\u5de5\u5355\u6807\u9898\u4e0d\u80fd\u4e3a\u7a7a", 200);
        String nextContent = content == null ? existing.getContent() : this.requiredContent(content);
        String nextSeverity = severity == null ? existing.getSeverity() : this.normalizeSeverity(severity);
        boolean bl = changed = !nextTitle.equals(existing.getTitle()) || !nextSeverity.equals(existing.getSeverity()) || !nextContent.equals(existing.getContent());
        if (changed) {
            this.mapper.updateTicketFields(id, nextTitle, nextSeverity, nextContent);
            this.mapper.insertEditHistory(id, handlerId, existing.getTitle(), nextTitle, existing.getSeverity(), nextSeverity, existing.getContent(), nextContent);
            this.mapper.insertHistory(id, existing.getStatus(), existing.getStatus(), handlerId, "\u6559\u5e08\u7f16\u8f91\u5de5\u5355\u4fe1\u606f");
        }
        return this.detailForTeacher(id);
    }

    public TicketAttachmentDownload downloadAttachment(Long currentUserId, boolean teacher, Long ticketId, Long attachmentId) {
        TicketAttachmentEntity attachment = this.mapper.selectAttachment(attachmentId);
        if (attachment == null) {
            throw this.notFound();
        }
        if (!ticketId.equals(attachment.getTicketId())) {
            throw this.notFound();
        }
        TicketEntity ticket = this.mapper.selectById(attachment.getTicketId());
        if (ticket == null || !teacher && !currentUserId.equals(ticket.getStudentId())) {
            throw this.forbidden();
        }
        Path path = this.uploadRoot.resolve(attachment.getStoragePath()).normalize();
        if (!path.startsWith(this.uploadRoot) || !Files.isRegularFile(path, new LinkOption[0])) {
            throw this.notFound();
        }
        String contentType = StringUtils.hasText((String)attachment.getContentType()) ? attachment.getContentType() : "application/octet-stream";
        return new TicketAttachmentDownload((Resource)new FileSystemResource(path), attachment.getOriginalName(), contentType);
    }

    private TicketResponse detail(Long id, boolean teacher) {
        Map<String, Object> row = this.mapper.selectRow(id);
        if (row == null) {
            throw this.notFound();
        }
        return this.fromRow(row, true, teacher);
    }

    private TicketResponse fromRow(Map<String, Object> row, boolean includeTimeline, boolean teacher) {
        Long id = this.number(row.get("id"));
        String attachmentBase = teacher ? "/api/teacher/tickets/" : "/api/tickets/";
        List<TicketAttachmentResponse> attachments = includeTimeline ? this.mapper.selectAttachments(id).stream().map(a -> new TicketAttachmentResponse(a.getId(), a.getOriginalName(), a.getContentType(), a.getFileSize(), a.getCreatedAt(), attachmentBase + id + "/attachments/" + a.getId())).toList() : List.of();
        List<TicketHistoryResponse> history = includeTimeline ? this.mapper.selectHistory(id).stream().map(h -> new TicketHistoryResponse(this.number(h.get("id")), this.text(h.get("fromStatus")), this.text(h.get("toStatus")), this.number(h.get("changedBy")), this.text(h.get("changedByName")), this.text(h.get("note")), this.time(h.get("createdAt")))).toList() : List.of();
        List<TicketEditResponse> edits = includeTimeline ? this.mapper.selectEditHistory(id).stream().map(e -> new TicketEditResponse(this.number(e.get("id")), this.number(e.get("changedBy")), this.text(e.get("oldTitle")), this.text(e.get("newTitle")), this.text(e.get("oldSeverity")), this.text(e.get("newSeverity")), this.text(e.get("oldContent")), this.text(e.get("newContent")), this.time(e.get("createdAt")))).toList() : List.of();
        return new TicketResponse(id, this.number(row.get("studentId")), this.text(row.get("studentName")), this.text(row.get("studentUsername")), this.text(row.get("studentNo")), this.text(row.get("groupName")), this.text(row.get("studentStatus")), this.text(row.get("title")), this.text(row.get("severity")), this.text(row.get("content")), this.text(row.get("originalContent")), this.text(row.get("status")), this.number(row.get("handlerId")), this.text(row.get("handlerName")), this.text(row.get("handlingDescription")), this.time(row.get("createdAt")), this.time(row.get("updatedAt")), this.time(row.get("closedAt")), attachments, history, edits);
    }

    private void validateFiles(List<MultipartFile> files) {
        if (files.size() > 5) {
            throw this.bad("\u6700\u591a\u4e0a\u4f205\u5f20\u622a\u56fe");
        }
        long total = 0L;
        for (MultipartFile file : files) {
            String ext;
            if (file.getSize() > 0xA00000L) {
                throw this.bad("\u5355\u5f20\u622a\u56fe\u4e0d\u80fd\u8d85\u8fc710MB");
            }
            if ((total += file.getSize()) > 0x1E00000L) {
                throw this.bad("\u622a\u56fe\u603b\u5927\u5c0f\u4e0d\u80fd\u8d85\u8fc730MB");
            }
            String type = file.getContentType() == null ? "" : file.getContentType().toLowerCase(Locale.ROOT);
            String name = StringUtils.getFilename((String)file.getOriginalFilename());
            String string = ext = name != null && name.lastIndexOf(46) >= 0 ? name.substring(name.lastIndexOf(46) + 1).toLowerCase(Locale.ROOT) : "";
            if (!IMAGE_TYPES.contains(type) || !List.of("png", "jpg", "jpeg", "gif", "webp", "bmp").contains(ext)) {
                throw this.bad("\u53ea\u652f\u6301 PNG\u3001JPG\u3001GIF\u3001WEBP \u6216 BMP \u622a\u56fe");
            }
            try {
                InputStream input = file.getInputStream();
                try {
                    String detected = this.detectImageType(input.readNBytes(12));
                    String expected = switch (ext) {
                        case "jpg", "jpeg" -> "image/jpeg";
                        case "png" -> "image/png";
                        case "gif" -> "image/gif";
                        case "webp" -> "image/webp";
                        case "bmp" -> "image/bmp";
                        default -> "";
                    };
                    if (type.equals(detected) && expected.equals(detected)) continue;
                    throw this.bad("\u622a\u56fe\u5185\u5bb9\u4e0e\u6587\u4ef6\u7c7b\u578b\u4e0d\u5339\u914d");
                }
                finally {
                    if (input == null) continue;
                    input.close();
                }
            }
            catch (IOException e) {
                throw this.bad("\u622a\u56fe\u65e0\u6cd5\u8bfb\u53d6");
            }
        }
    }

    private String detectImageType(byte[] bytes) {
        if (bytes.length >= 8 && (bytes[0] & 0xFF) == 137 && bytes[1] == 80 && bytes[2] == 78 && bytes[3] == 71) {
            return "image/png";
        }
        if (bytes.length >= 3 && (bytes[0] & 0xFF) == 255 && (bytes[1] & 0xFF) == 216 && (bytes[2] & 0xFF) == 255) {
            return "image/jpeg";
        }
        if (bytes.length >= 6 && bytes[0] == 71 && bytes[1] == 73 && bytes[2] == 70) {
            return "image/gif";
        }
        if (bytes.length >= 2 && bytes[0] == 66 && bytes[1] == 77) {
            return "image/bmp";
        }
        if (bytes.length >= 12 && bytes[0] == 82 && bytes[1] == 73 && bytes[2] == 70 && bytes[3] == 70 && bytes[8] == 87 && bytes[9] == 69 && bytes[10] == 66 && bytes[11] == 80) {
            return "image/webp";
        }
        return "";
    }

    private void saveFiles(Long ticketId, List<MultipartFile> files) {
        if (files.isEmpty()) {
            return;
        }
        final Path ticketDir = this.uploadRoot.resolve(String.valueOf(ticketId)).normalize();
        final ArrayList<Path> saved = new ArrayList<Path>();
        try {
            Files.createDirectories(ticketDir, new FileAttribute[0]);
            for (MultipartFile file : files) {
                String original = StringUtils.getFilename((String)file.getOriginalFilename());
                if (!StringUtils.hasText((String)original)) {
                    original = "screenshot";
                }
                String ext = original.lastIndexOf(46) >= 0 ? original.substring(original.lastIndexOf(46)).toLowerCase(Locale.ROOT) : "";
                String storageName = UUID.randomUUID().toString().replace("-", "") + ext;
                Path target = ticketDir.resolve(storageName).normalize();
                try (InputStream input = file.getInputStream();){
                    Files.copy(input, target, new CopyOption[0]);
                }
                saved.add(target);
                TicketAttachmentEntity attachment = new TicketAttachmentEntity();
                attachment.setTicketId(ticketId);
                attachment.setOriginalName(original.length() > 255 ? original.substring(0, 255) : original);
                attachment.setStorageName(storageName);
                attachment.setStoragePath(ticketId + "/" + storageName);
                attachment.setContentType(file.getContentType());
                attachment.setFileSize(file.getSize());
                this.mapper.insertAttachment(attachment);
            }
            if (TransactionSynchronizationManager.isSynchronizationActive()) {
                TransactionSynchronizationManager.registerSynchronization((TransactionSynchronization)new TransactionSynchronization(){

                    public void afterCompletion(int status) {
                        if (status == 1) {
                            TicketService.this.deleteSavedFiles(saved, ticketDir);
                        }
                    }
                });
            }
        }
        catch (IOException e) {
            this.deleteSavedFiles(saved, ticketDir);
            throw new ResponseStatusException((HttpStatusCode)HttpStatus.INTERNAL_SERVER_ERROR, "\u622a\u56fe\u4fdd\u5b58\u5931\u8d25");
        }
        catch (RuntimeException e) {
            this.deleteSavedFiles(saved, ticketDir);
            throw e;
        }
    }

    private void deleteSavedFiles(List<Path> saved, Path ticketDir) {
        for (Path path : saved) {
            try {
                Files.deleteIfExists(path);
            }
            catch (IOException iOException) {}
        }
        try {
            Files.deleteIfExists(ticketDir);
        }
        catch (IOException iOException) {
            // empty catch block
        }
    }

    private String requiredText(String value, String message, int maxLength) {
        if (!StringUtils.hasText((String)value)) {
            throw this.bad(message);
        }
        String normalized = value.trim();
        if (normalized.length() > maxLength) {
            throw this.bad("\u6587\u672c\u4e0d\u80fd\u8d85\u8fc7" + maxLength + "\u4e2a\u5b57\u7b26");
        }
        return normalized;
    }

    private String requiredContent(String value) {
        if (!StringUtils.hasText((String)value)) {
            throw this.bad("\u5de5\u5355\u63cf\u8ff0\u4e0d\u80fd\u4e3a\u7a7a");
        }
        if (value.length() > 100000) {
            throw this.bad("\u6587\u672c\u4e0d\u80fd\u8d85\u8fc7100000\u4e2a\u5b57\u7b26");
        }
        return value;
    }

    private String normalizeSeverity(String raw) {
        String value;
        String string = value = raw == null || raw.isBlank() ? "SUGGESTION" : raw.trim().toUpperCase(Locale.ROOT);
        if ("\u4e25\u91cd".equals(value)) {
            value = "SEVERE";
        }
        if ("\u4e2d\u5ea6".equals(value)) {
            value = "MODERATE";
        }
        if ("\u5efa\u8bae".equals(value)) {
            value = "SUGGESTION";
        }
        if (!SEVERITIES.contains(value)) {
            throw this.bad("\u5de5\u5355\u7c7b\u578b\u53ea\u80fd\u662f\u4e25\u91cd\u3001\u4e2d\u5ea6\u6216\u5efa\u8bae");
        }
        return value;
    }

    private String normalizeStatus(String raw) {
        String value;
        String string = value = raw == null ? "" : raw.trim().toUpperCase(Locale.ROOT);
        if ("\u672a\u5ba1\u6838".equals(value)) {
            value = UNREVIEWED;
        }
        if ("\u89e3\u51b3\u4e2d".equals(value)) {
            value = IN_PROGRESS;
        }
        if ("\u8ba1\u5212\u89e3\u51b3".equals(value)) {
            value = PLANNED;
        }
        if ("\u9a73\u56de".equals(value)) {
            value = REJECTED;
        }
        if ("\u5df2\u89e3\u51b3".equals(value)) {
            value = RESOLVED;
        }
        if (!STATUSES.contains(value)) {
            throw this.bad("\u5de5\u5355\u72b6\u6001\u65e0\u6548");
        }
        return value;
    }

    private String normalizeOptionalStatus(String raw) {
        return raw == null || raw.isBlank() ? null : this.normalizeStatus(raw);
    }

    private String normalizeOptionalSeverity(String raw) {
        return raw == null || raw.isBlank() ? null : this.normalizeSeverity(raw);
    }

    private String normalizeStudentStatus(String raw) {
        if (raw == null || raw.isBlank()) {
            return null;
        }
        String value = raw.trim().toUpperCase(Locale.ROOT);
        if (!List.of("ACTIVE", "DISABLED").contains(value)) {
            throw this.bad("\u5b66\u751f\u72b6\u6001\u65e0\u6548");
        }
        return value;
    }

    private boolean allowedTransition(String from, String to) {
        return switch (from == null ? "" : from) {
            case UNREVIEWED -> List.of(IN_PROGRESS, PLANNED, REJECTED, RESOLVED).contains(to);
            case IN_PROGRESS -> List.of(PLANNED, REJECTED, RESOLVED).contains(to);
            case PLANNED -> List.of(IN_PROGRESS, REJECTED, RESOLVED).contains(to);
            default -> false;
        };
    }

    private ResponseStatusException bad(String message) {
        return new ResponseStatusException((HttpStatusCode)HttpStatus.BAD_REQUEST, message);
    }

    private ResponseStatusException notFound() {
        return new ResponseStatusException((HttpStatusCode)HttpStatus.NOT_FOUND, "\u5de5\u5355\u4e0d\u5b58\u5728");
    }

    private ResponseStatusException forbidden() {
        return new ResponseStatusException((HttpStatusCode)HttpStatus.FORBIDDEN, "\u65e0\u6743\u8bbf\u95ee\u6b64\u9644\u4ef6");
    }

    private Long number(Object value) {
        Long l;
        if (value instanceof Number) {
            Number n = (Number)value;
            l = n.longValue();
        } else {
            l = value == null ? null : Long.valueOf(value.toString());
        }
        return l;
    }

    private String text(Object value) {
        return value == null ? "" : value.toString();
    }

    private LocalDateTime time(Object value) {
        if (value instanceof LocalDateTime) {
            LocalDateTime t = (LocalDateTime)value;
            return t;
        }
        if (value instanceof Timestamp) {
            Timestamp t = (Timestamp)value;
            return t.toLocalDateTime();
        }
        return value == null ? null : LocalDateTime.parse(value.toString().replace(' ', 'T').replaceAll("\\.0$", ""));
    }
}

