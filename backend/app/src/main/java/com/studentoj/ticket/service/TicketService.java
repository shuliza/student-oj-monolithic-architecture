package com.studentoj.ticket.service;

import com.studentoj.ticket.dto.TicketAttachmentDownload;
import com.studentoj.ticket.dto.TicketAttachmentResponse;
import com.studentoj.ticket.dto.TicketEditResponse;
import com.studentoj.ticket.dto.TicketHistoryResponse;
import com.studentoj.ticket.dto.TicketPageResponse;
import com.studentoj.ticket.dto.TicketResponse;
import com.studentoj.ticket.entity.TicketAttachmentEntity;
import com.studentoj.ticket.entity.TicketEntity;
import com.studentoj.ticket.mapper.TicketMapper;
import com.studentoj.notification.service.NotificationService;
import java.io.IOException;
import java.io.InputStream;
import java.nio.file.Files;
import java.nio.file.Path;
import java.time.LocalDateTime;
import java.util.ArrayList;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.UUID;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.core.io.FileSystemResource;
import org.springframework.http.HttpStatus;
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
    private static final List<String> STATUSES = List.of(UNREVIEWED, IN_PROGRESS, PLANNED, REJECTED, RESOLVED);
    private static final List<String> SEVERITIES = List.of("SEVERE", "MODERATE", "SUGGESTION");
    private static final long MAX_FILE_SIZE = 10L * 1024 * 1024;
    private static final long MAX_TOTAL_SIZE = 30L * 1024 * 1024;
    private static final int MAX_ATTACHMENTS = 5;
    private static final int MAX_TITLE_LENGTH = 200;
    private static final int MAX_CONTENT_LENGTH = 100_000;
    private static final List<String> IMAGE_TYPES = List.of("image/png", "image/jpeg", "image/gif", "image/webp", "image/bmp");

    private final TicketMapper mapper;
    private final Path uploadRoot;
    private final NotificationService notifications;

    @Autowired
    public TicketService(TicketMapper mapper, NotificationService notifications,
                         @Value("${studentoj.ticket.upload-dir:${STUDENTOJ_TICKET_UPLOAD_DIR:/app/data/tickets}}") String uploadDir) {
        this(mapper, uploadDir, notifications);
    }

    public TicketService(TicketMapper mapper, String uploadDir) {
        this(mapper, uploadDir, null);
    }

    public TicketService(TicketMapper mapper, String uploadDir, NotificationService notifications) {
        this.mapper = mapper;
        this.uploadRoot = Path.of(uploadDir).toAbsolutePath().normalize();
        this.notifications = notifications;
    }

    @Transactional
    public TicketResponse create(Long studentId, String title, String severity, String content, List<MultipartFile> files) {
        String safeTitle = requiredText(title, "工单标题不能为空", MAX_TITLE_LENGTH);
        String safeContent = requiredContent(content);
        String safeSeverity = normalizeSeverity(severity);
        List<MultipartFile> attachments = files == null ? List.of() : files.stream().filter(f -> f != null && !f.isEmpty()).toList();
        validateFiles(attachments);

        TicketEntity ticket = new TicketEntity();
        ticket.setStudentId(studentId);
        ticket.setTitle(safeTitle);
        ticket.setSeverity(safeSeverity);
        // Keep the description as plain text. In particular, do not run Markdown or HTML parsing here.
        ticket.setContent(safeContent);
        ticket.setOriginalContent(safeContent);
        ticket.setStatus(UNREVIEWED);
        mapper.insert(ticket);
        mapper.insertHistory(ticket.getId(), null, UNREVIEWED, studentId, "学生提交工单");
        saveFiles(ticket.getId(), attachments);
        return detailForStudent(studentId, ticket.getId());
    }

    public TicketPageResponse studentPage(Long studentId, int requestedPage, int requestedSize) {
        int page = Math.max(1, requestedPage);
        int size = Math.min(50, Math.max(1, requestedSize));
        long total = mapper.countByStudent(studentId);
        int offset = (page - 1) * size;
        List<TicketResponse> items = total <= offset ? List.of() : mapper.selectByStudent(studentId, size, offset).stream().map(row -> fromRow(row, false, false)).toList();
        return new TicketPageResponse(items, total, page, size);
    }

    public TicketPageResponse teacherPage(int requestedPage, int requestedSize, String status, String severity,
                                          String studentStatus, String groupName, String keyword) {
        int page = Math.max(1, requestedPage);
        int size = Math.min(100, Math.max(1, requestedSize));
        String normalizedStatus = normalizeOptionalStatus(status);
        String normalizedSeverity = normalizeOptionalSeverity(severity);
        String normalizedStudentStatus = normalizeStudentStatus(studentStatus);
        String normalizedGroup = groupName == null || groupName.isBlank() ? null : groupName.trim();
        String safeKeyword = keyword == null ? "" : keyword.trim();
        long total = mapper.countForTeacher(normalizedStatus, normalizedSeverity, normalizedStudentStatus, normalizedGroup, safeKeyword);
        int offset = (page - 1) * size;
        List<TicketResponse> items = total <= offset ? List.of() : mapper.selectForTeacher(normalizedStatus, normalizedSeverity,
                normalizedStudentStatus, normalizedGroup, safeKeyword, size, offset).stream().map(row -> fromRow(row, false, true)).toList();
        return new TicketPageResponse(items, total, page, size);
    }

    public TicketResponse detailForStudent(Long studentId, Long id) {
        TicketEntity ticket = mapper.selectById(id);
        if (ticket == null || !studentId.equals(ticket.getStudentId())) throw notFound();
        return detail(id, false);
    }

    public TicketResponse detailForTeacher(Long id) {
        if (mapper.selectById(id) == null) throw notFound();
        return detail(id, true);
    }

    @Transactional
    public TicketResponse updateStatus(Long id, Long handlerId, String status, String handlingDescription) {
        TicketEntity existing = mapper.selectById(id);
        if (existing == null) throw notFound();
        String nextStatus = normalizeStatus(status);
        String note = handlingDescription == null ? "" : handlingDescription;
        if (note.length() > MAX_CONTENT_LENGTH) throw bad("处理说明不能超过" + MAX_CONTENT_LENGTH + "个字符");
        if (!existing.getStatus().equals(nextStatus) && !allowedTransition(existing.getStatus(), nextStatus)) {
            throw bad("不允许从当前工单状态流转到目标状态");
        }
        boolean changed = !nextStatus.equals(existing.getStatus()) || !note.equals(existing.getHandlingDescription() == null ? "" : existing.getHandlingDescription());
        LocalDateTime closedAt = (REJECTED.equals(nextStatus) || RESOLVED.equals(nextStatus))
                ? (existing.getClosedAt() == null ? LocalDateTime.now() : existing.getClosedAt()) : null;
        mapper.updateStatus(id, nextStatus, handlerId, note, closedAt);
        if (changed) {
            mapper.insertHistory(id, existing.getStatus(), nextStatus, handlerId, note);
            if (!existing.getStatus().equals(nextStatus) && (REJECTED.equals(nextStatus) || RESOLVED.equals(nextStatus)) && notifications != null) {
                notifications.createTicketStatusNotification(existing.getStudentId(), id, nextStatus, handlerId);
            }
        }
        return detailForTeacher(id);
    }

    @Transactional
    public TicketResponse updateDescription(Long id, Long handlerId, String content) {
        TicketEntity existing = mapper.selectById(id);
        if (existing == null) throw notFound();
        return updateTicket(id, handlerId, existing.getTitle(), content, existing.getSeverity());
    }

    @Transactional
    public TicketResponse updateTicket(Long id, Long handlerId, String title, String content, String severity) {
        TicketEntity existing = mapper.selectById(id);
        if (existing == null) throw notFound();
        String nextTitle = title == null ? existing.getTitle() : requiredText(title, "工单标题不能为空", MAX_TITLE_LENGTH);
        String nextContent = content == null ? existing.getContent() : requiredContent(content);
        String nextSeverity = severity == null ? existing.getSeverity() : normalizeSeverity(severity);
        boolean changed = !nextTitle.equals(existing.getTitle()) || !nextSeverity.equals(existing.getSeverity()) || !nextContent.equals(existing.getContent());
        if (changed) {
            mapper.updateTicketFields(id, nextTitle, nextSeverity, nextContent);
            mapper.insertEditHistory(id, handlerId, existing.getTitle(), nextTitle, existing.getSeverity(), nextSeverity,
                    existing.getContent(), nextContent);
            mapper.insertHistory(id, existing.getStatus(), existing.getStatus(), handlerId, "教师编辑工单信息");
        }
        return detailForTeacher(id);
    }

    public TicketAttachmentDownload downloadAttachment(Long currentUserId, boolean teacher, Long ticketId, Long attachmentId) {
        TicketAttachmentEntity attachment = mapper.selectAttachment(attachmentId);
        if (attachment == null) throw notFound();
        if (!ticketId.equals(attachment.getTicketId())) throw notFound();
        TicketEntity ticket = mapper.selectById(attachment.getTicketId());
        if (ticket == null || (!teacher && !currentUserId.equals(ticket.getStudentId()))) throw forbidden();
        Path path = uploadRoot.resolve(attachment.getStoragePath()).normalize();
        if (!path.startsWith(uploadRoot) || !Files.isRegularFile(path)) throw notFound();
        String contentType = StringUtils.hasText(attachment.getContentType()) ? attachment.getContentType() : "application/octet-stream";
        return new TicketAttachmentDownload(new FileSystemResource(path), attachment.getOriginalName(), contentType);
    }

    private TicketResponse detail(Long id, boolean teacher) {
        Map<String, Object> row = mapper.selectRow(id);
        if (row == null) throw notFound();
        return fromRow(row, true, teacher);
    }

    private TicketResponse fromRow(Map<String, Object> row, boolean includeTimeline, boolean teacher) {
        Long id = number(row.get("id"));
        String attachmentBase = teacher ? "/api/teacher/tickets/" : "/api/tickets/";
        List<TicketAttachmentResponse> attachments = includeTimeline ? mapper.selectAttachments(id).stream().map(a -> new TicketAttachmentResponse(
                a.getId(), a.getOriginalName(), a.getContentType(), a.getFileSize(), a.getCreatedAt(), attachmentBase + id + "/attachments/" + a.getId())).toList() : List.of();
        List<TicketHistoryResponse> history = includeTimeline ? mapper.selectHistory(id).stream().map(h -> new TicketHistoryResponse(
                number(h.get("id")), text(h.get("fromStatus")), text(h.get("toStatus")), number(h.get("changedBy")),
                text(h.get("changedByName")), text(h.get("note")), time(h.get("createdAt")))).toList() : List.of();
        List<TicketEditResponse> edits = includeTimeline ? mapper.selectEditHistory(id).stream().map(e -> new TicketEditResponse(
                number(e.get("id")), number(e.get("changedBy")), text(e.get("oldTitle")), text(e.get("newTitle")),
                text(e.get("oldSeverity")), text(e.get("newSeverity")), text(e.get("oldContent")), text(e.get("newContent")),
                time(e.get("createdAt")))).toList() : List.of();
        return new TicketResponse(id, number(row.get("studentId")), text(row.get("studentName")), text(row.get("studentUsername")),
                text(row.get("studentNo")), text(row.get("groupName")), text(row.get("studentStatus")),
                text(row.get("title")), text(row.get("severity")), text(row.get("content")), text(row.get("originalContent")), text(row.get("status")),
                number(row.get("handlerId")), text(row.get("handlerName")), text(row.get("handlingDescription")), time(row.get("createdAt")),
                time(row.get("updatedAt")), time(row.get("closedAt")), attachments, history, edits);
    }

    private void validateFiles(List<MultipartFile> files) {
        if (files.size() > MAX_ATTACHMENTS) throw bad("最多上传" + MAX_ATTACHMENTS + "张截图");
        long total = 0;
        for (MultipartFile file : files) {
            if (file.getSize() > MAX_FILE_SIZE) throw bad("单张截图不能超过10MB");
            total += file.getSize();
            if (total > MAX_TOTAL_SIZE) throw bad("截图总大小不能超过30MB");
            String type = file.getContentType() == null ? "" : file.getContentType().toLowerCase(Locale.ROOT);
            String name = StringUtils.getFilename(file.getOriginalFilename());
            String ext = name != null && name.lastIndexOf('.') >= 0 ? name.substring(name.lastIndexOf('.') + 1).toLowerCase(Locale.ROOT) : "";
            if (!IMAGE_TYPES.contains(type) || !List.of("png", "jpg", "jpeg", "gif", "webp", "bmp").contains(ext)) {
                throw bad("只支持 PNG、JPG、GIF、WEBP 或 BMP 截图");
            }
            try (InputStream input = file.getInputStream()) {
                String detected = detectImageType(input.readNBytes(12));
                String expected = switch (ext) {
                    case "jpg", "jpeg" -> "image/jpeg";
                    case "png" -> "image/png";
                    case "gif" -> "image/gif";
                    case "webp" -> "image/webp";
                    case "bmp" -> "image/bmp";
                    default -> "";
                };
                if (!type.equals(detected) || !expected.equals(detected)) throw bad("截图内容与文件类型不匹配");
            } catch (IOException e) {
                throw bad("截图无法读取");
            }
        }
    }

    private String detectImageType(byte[] bytes) {
        if (bytes.length >= 8 && (bytes[0] & 0xff) == 0x89 && bytes[1] == 0x50 && bytes[2] == 0x4e && bytes[3] == 0x47) return "image/png";
        if (bytes.length >= 3 && (bytes[0] & 0xff) == 0xff && (bytes[1] & 0xff) == 0xd8 && (bytes[2] & 0xff) == 0xff) return "image/jpeg";
        if (bytes.length >= 6 && bytes[0] == 'G' && bytes[1] == 'I' && bytes[2] == 'F') return "image/gif";
        if (bytes.length >= 2 && bytes[0] == 'B' && bytes[1] == 'M') return "image/bmp";
        if (bytes.length >= 12 && bytes[0] == 'R' && bytes[1] == 'I' && bytes[2] == 'F' && bytes[3] == 'F'
                && bytes[8] == 'W' && bytes[9] == 'E' && bytes[10] == 'B' && bytes[11] == 'P') return "image/webp";
        return "";
    }

    private void saveFiles(Long ticketId, List<MultipartFile> files) {
        if (files.isEmpty()) return;
        Path ticketDir = uploadRoot.resolve(String.valueOf(ticketId)).normalize();
        List<Path> saved = new ArrayList<>();
        try {
            Files.createDirectories(ticketDir);
            for (MultipartFile file : files) {
                String original = StringUtils.getFilename(file.getOriginalFilename());
                if (!StringUtils.hasText(original)) original = "screenshot";
                String ext = original.lastIndexOf('.') >= 0 ? original.substring(original.lastIndexOf('.')).toLowerCase(Locale.ROOT) : "";
                String storageName = UUID.randomUUID().toString().replace("-", "") + ext;
                Path target = ticketDir.resolve(storageName).normalize();
                try (InputStream input = file.getInputStream()) {
                    Files.copy(input, target);
                }
                saved.add(target);
                TicketAttachmentEntity attachment = new TicketAttachmentEntity();
                attachment.setTicketId(ticketId);
                attachment.setOriginalName(original.length() > 255 ? original.substring(0, 255) : original);
                attachment.setStorageName(storageName);
                attachment.setStoragePath(ticketId + "/" + storageName);
                attachment.setContentType(file.getContentType());
                attachment.setFileSize(file.getSize());
                mapper.insertAttachment(attachment);
            }
            if (TransactionSynchronizationManager.isSynchronizationActive()) {
                TransactionSynchronizationManager.registerSynchronization(new TransactionSynchronization() {
                    @Override public void afterCompletion(int status) {
                        if (status == STATUS_ROLLED_BACK) deleteSavedFiles(saved, ticketDir);
                    }
                });
            }
        } catch (IOException e) {
            deleteSavedFiles(saved, ticketDir);
            throw new ResponseStatusException(HttpStatus.INTERNAL_SERVER_ERROR, "截图保存失败");
        } catch (RuntimeException e) {
            deleteSavedFiles(saved, ticketDir);
            throw e;
        }
    }

    private void deleteSavedFiles(List<Path> saved, Path ticketDir) {
        for (Path path : saved) {
            try { Files.deleteIfExists(path); } catch (IOException ignored) { }
        }
        try { Files.deleteIfExists(ticketDir); } catch (IOException ignored) { }
    }

    private String requiredText(String value, String message, int maxLength) {
        if (!StringUtils.hasText(value)) throw bad(message);
        String normalized = value.trim();
        if (normalized.length() > maxLength) throw bad("文本不能超过" + maxLength + "个字符");
        return normalized;
    }

    private String requiredContent(String value) {
        if (!StringUtils.hasText(value)) throw bad("工单描述不能为空");
        if (value.length() > MAX_CONTENT_LENGTH) throw bad("文本不能超过" + MAX_CONTENT_LENGTH + "个字符");
        return value;
    }

    private String normalizeSeverity(String raw) {
        String value = raw == null || raw.isBlank() ? "SUGGESTION" : raw.trim().toUpperCase(Locale.ROOT);
        if ("严重".equals(value)) value = "SEVERE";
        if ("中度".equals(value)) value = "MODERATE";
        if ("建议".equals(value)) value = "SUGGESTION";
        if (!SEVERITIES.contains(value)) throw bad("工单类型只能是严重、中度或建议");
        return value;
    }

    private String normalizeStatus(String raw) {
        String value = raw == null ? "" : raw.trim().toUpperCase(Locale.ROOT);
        if ("未审核".equals(value)) value = UNREVIEWED;
        if ("解决中".equals(value)) value = IN_PROGRESS;
        if ("计划解决".equals(value)) value = PLANNED;
        if ("驳回".equals(value)) value = REJECTED;
        if ("已解决".equals(value)) value = RESOLVED;
        if (!STATUSES.contains(value)) throw bad("工单状态无效");
        return value;
    }

    private String normalizeOptionalStatus(String raw) { return raw == null || raw.isBlank() ? null : normalizeStatus(raw); }
    private String normalizeOptionalSeverity(String raw) { return raw == null || raw.isBlank() ? null : normalizeSeverity(raw); }
    private String normalizeStudentStatus(String raw) {
        if (raw == null || raw.isBlank()) return null;
        String value = raw.trim().toUpperCase(Locale.ROOT);
        if (!List.of("ACTIVE", "DISABLED").contains(value)) throw bad("学生状态无效");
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
    private ResponseStatusException bad(String message) { return new ResponseStatusException(HttpStatus.BAD_REQUEST, message); }
    private ResponseStatusException notFound() { return new ResponseStatusException(HttpStatus.NOT_FOUND, "工单不存在"); }
    private ResponseStatusException forbidden() { return new ResponseStatusException(HttpStatus.FORBIDDEN, "无权访问此附件"); }
    private Long number(Object value) { return value instanceof Number n ? n.longValue() : value == null ? null : Long.valueOf(value.toString()); }
    private String text(Object value) { return value == null ? "" : value.toString(); }
    private LocalDateTime time(Object value) {
        if (value instanceof LocalDateTime t) return t;
        if (value instanceof java.sql.Timestamp t) return t.toLocalDateTime();
        return value == null ? null : LocalDateTime.parse(value.toString().replace(' ', 'T').replaceAll("\\.0$", ""));
    }
}
