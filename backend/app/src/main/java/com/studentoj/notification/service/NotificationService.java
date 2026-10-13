package com.studentoj.notification.service;

import com.studentoj.common.web.HtmlSanitizer;
import com.studentoj.notification.dto.NotificationRequest;
import com.studentoj.notification.dto.NotificationResponse;
import com.studentoj.notification.entity.NotificationEntity;
import com.studentoj.notification.mapper.NotificationMapper;
import java.time.LocalDateTime;
import java.util.List;
import java.util.Map;
import org.springframework.scheduling.annotation.Scheduled;
import org.springframework.stereotype.Service;
import org.springframework.util.StringUtils;
import org.springframework.web.server.ResponseStatusException;
import org.springframework.http.HttpStatus;

@Service
public class NotificationService {
    private final NotificationMapper mapper;

    public NotificationService(NotificationMapper mapper) { this.mapper = mapper; }

    public void createTicketStatusNotification(Long studentId, Long ticketId, String ticketStatus, Long creatorId) {
        if (studentId == null || ticketId == null || ticketStatus == null) return;
        boolean resolved = "RESOLVED".equals(ticketStatus);
        NotificationEntity notification = new NotificationEntity();
        notification.setTitle(resolved ? "工单已解决" : "工单已驳回");
        notification.setContent(resolved
                ? "感谢，你提交的工单 #" + ticketId + " 已被解决了"
                : "你提交的工单 #" + ticketId + " 已被驳回，请查看处理说明");
        notification.setLink("/student/tickets?ticketId=" + ticketId);
        notification.setRecipientUserId(studentId);
        notification.setPublishAt(LocalDateTime.now().withNano(0));
        notification.setStatus("PUBLISHED");
        notification.setCreatedBy(creatorId == null ? 0L : creatorId);
        mapper.insert(notification);
    }

    public List<NotificationResponse> teacherList() {
        publishDue();
        return mapper.selectAll().stream().map(n -> toResponse(n, false)).toList();
    }

    public List<NotificationResponse> studentList(Long userId, int limit) {
        publishDue();
        int safeLimit = Math.max(1, Math.min(limit, 100));
        return mapper.selectVisibleWithRead(userId, LocalDateTime.now(), safeLimit).stream().map(this::fromMap).toList();
    }

    public int unreadCount(Long userId) {
        publishDue();
        return mapper.countUnread(userId, LocalDateTime.now());
    }

    public void markRead(Long userId, Long notificationId) {
        publishDue();
        if (mapper.countVisibleById(userId, notificationId, LocalDateTime.now()) == 0) {
            throw new ResponseStatusException(HttpStatus.NOT_FOUND, "通知不存在");
        }
        mapper.markRead(userId, notificationId);
    }

    public NotificationResponse create(NotificationRequest request, Long creatorId) {
        NotificationFields fields = validate(request);
        NotificationEntity notification = new NotificationEntity();
        notification.setTitle(fields.title());
        notification.setContent(fields.content());
        notification.setPublishAt(fields.publishAt());
        notification.setStatus(fields.status());
        notification.setCreatedBy(creatorId);
        mapper.insert(notification);
        NotificationEntity persisted = notification.getId() == null ? null : mapper.selectById(notification.getId());
        return toResponse(persisted == null ? notification : persisted, false);
    }

    public NotificationResponse update(Long id, NotificationRequest request) {
        if (id == null) throw bad("通知 ID 不能为空");
        requirePublicAnnouncement(id);
        NotificationFields fields = validate(request);
        if (mapper.update(id, fields.title(), fields.content(), fields.publishAt(), fields.status()) == 0) {
            throw new ResponseStatusException(HttpStatus.NOT_FOUND, "通知不存在");
        }
        NotificationEntity persisted = mapper.selectById(id);
        if (persisted == null) throw new ResponseStatusException(HttpStatus.NOT_FOUND, "通知不存在");
        return toResponse(persisted, false);
    }

    public void delete(Long id) {
        requirePublicAnnouncement(id);
        if (mapper.delete(id) == 0) throw new ResponseStatusException(HttpStatus.NOT_FOUND, "通知不存在");
    }

    private void requirePublicAnnouncement(Long id) {
        NotificationEntity notice = mapper.selectById(id);
        if (notice == null || notice.getRecipientUserId() != null
                || "工单已解决".equals(notice.getTitle()) || "工单已驳回".equals(notice.getTitle())
                || (notice.getLink() != null && notice.getLink().matches("^/student/tickets\\?ticketId=[0-9]+$"))) {
            throw new ResponseStatusException(HttpStatus.NOT_FOUND, "公告不存在");
        }
    }

    @Scheduled(fixedDelayString = "${studentoj.notification.publish-interval-ms:30000}")
    public void publishDue() { mapper.publishDue(LocalDateTime.now()); }

    private NotificationFields validate(NotificationRequest request) {
        if (request == null || !StringUtils.hasText(request.title()) || !StringUtils.hasText(request.content())) {
            throw bad("通知标题和内容不能为空");
        }
        String status = StringUtils.hasText(request.status()) ? request.status().trim().toUpperCase() : "PUBLISHED";
        if (!List.of("DRAFT", "SCHEDULED", "PUBLISHED").contains(status)) throw bad("无效的通知状态");
        LocalDateTime publishAt = request.publishAt();
        if ("SCHEDULED".equals(status) && publishAt == null) throw bad("定时通知必须设置发布时间");
        if ("PUBLISHED".equals(status) && publishAt == null) publishAt = LocalDateTime.now().withNano(0);
        return new NotificationFields(request.title().trim(), HtmlSanitizer.normalizeLegacyTables(request.content().trim()), publishAt, status);
    }

    private ResponseStatusException bad(String message) { return new ResponseStatusException(HttpStatus.BAD_REQUEST, message); }
    private NotificationResponse toResponse(NotificationEntity n, boolean read) {
        return new NotificationResponse(n.getId(), n.getTitle(), n.getContent(), n.getLink(), n.getPublishAt(), n.getStatus(), n.getCreatedAt(), read);
    }
    private NotificationResponse fromMap(Map<String, Object> row) {
        NotificationEntity n = new NotificationEntity();
        n.setId(number(row.get("id"))); n.setTitle((String) row.get("title")); n.setContent((String) row.get("content")); n.setLink((String) row.get("link"));
        n.setPublishAt(time(row.get("publishAt"))); n.setStatus((String) row.get("status")); n.setCreatedAt(time(row.get("createdAt")));
        return toResponse(n, number(row.get("readFlag")) != null && number(row.get("readFlag")) > 0);
    }
    private Long number(Object value) { return value instanceof Number n ? n.longValue() : value == null ? null : Long.valueOf(value.toString()); }
    private LocalDateTime time(Object value) {
        if (value instanceof LocalDateTime t) return t;
        if (value instanceof java.sql.Timestamp t) return t.toLocalDateTime();
        return value == null ? null : LocalDateTime.parse(value.toString().replace(' ', 'T').replaceAll("\\.0$", ""));
    }
    private record NotificationFields(String title, String content, LocalDateTime publishAt, String status) {}
}
