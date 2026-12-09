/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  org.springframework.http.HttpStatus
 *  org.springframework.http.HttpStatusCode
 *  org.springframework.scheduling.annotation.Scheduled
 *  org.springframework.stereotype.Service
 *  org.springframework.util.StringUtils
 *  org.springframework.web.server.ResponseStatusException
 */
package com.studentoj.notification.service;

import com.studentoj.common.web.HtmlSanitizer;
import com.studentoj.notification.dto.NotificationRequest;
import com.studentoj.notification.dto.NotificationResponse;
import com.studentoj.notification.entity.NotificationEntity;
import com.studentoj.notification.mapper.NotificationMapper;
import java.sql.Timestamp;
import java.time.LocalDateTime;
import java.util.List;
import java.util.Map;
import org.springframework.http.HttpStatus;
import org.springframework.http.HttpStatusCode;
import org.springframework.scheduling.annotation.Scheduled;
import org.springframework.stereotype.Service;
import org.springframework.util.StringUtils;
import org.springframework.web.server.ResponseStatusException;

@Service
public class NotificationService {
    private final NotificationMapper mapper;

    public NotificationService(NotificationMapper mapper) {
        this.mapper = mapper;
    }

    public void createTicketStatusNotification(Long studentId, Long ticketId, String ticketStatus, Long creatorId) {
        if (studentId == null || ticketId == null || ticketStatus == null) {
            return;
        }
        boolean resolved = "RESOLVED".equals(ticketStatus);
        NotificationEntity notification = new NotificationEntity();
        notification.setTitle(resolved ? "\u5de5\u5355\u5df2\u89e3\u51b3" : "\u5de5\u5355\u5df2\u9a73\u56de");
        notification.setContent(resolved ? "\u611f\u8c22\uff0c\u4f60\u63d0\u4ea4\u7684\u5de5\u5355 #" + ticketId + " \u5df2\u88ab\u89e3\u51b3\u4e86" : "\u4f60\u63d0\u4ea4\u7684\u5de5\u5355 #" + ticketId + " \u5df2\u88ab\u9a73\u56de\uff0c\u8bf7\u67e5\u770b\u5904\u7406\u8bf4\u660e");
        notification.setLink("/student/tickets?ticketId=" + ticketId);
        notification.setRecipientUserId(studentId);
        notification.setPublishAt(LocalDateTime.now().withNano(0));
        notification.setStatus("PUBLISHED");
        notification.setCreatedBy(creatorId == null ? 0L : creatorId);
        this.mapper.insert(notification);
    }

    public List<NotificationResponse> teacherList() {
        this.publishDue();
        return this.mapper.selectAll().stream().map(n -> this.toResponse((NotificationEntity)n, false)).toList();
    }

    public List<NotificationResponse> studentList(Long userId, int limit) {
        this.publishDue();
        int safeLimit = Math.max(1, Math.min(limit, 100));
        return this.mapper.selectVisibleWithRead(userId, LocalDateTime.now(), safeLimit).stream().map(this::fromMap).toList();
    }

    public int unreadCount(Long userId) {
        this.publishDue();
        return this.mapper.countUnread(userId, LocalDateTime.now());
    }

    public void markRead(Long userId, Long notificationId) {
        this.publishDue();
        if (this.mapper.countVisibleById(userId, notificationId, LocalDateTime.now()) == 0) {
            throw new ResponseStatusException((HttpStatusCode)HttpStatus.NOT_FOUND, "\u901a\u77e5\u4e0d\u5b58\u5728");
        }
        this.mapper.markRead(userId, notificationId);
    }

    public NotificationResponse create(NotificationRequest request, Long creatorId) {
        NotificationFields fields = this.validate(request);
        NotificationEntity notification = new NotificationEntity();
        notification.setTitle(fields.title());
        notification.setContent(fields.content());
        notification.setPublishAt(fields.publishAt());
        notification.setStatus(fields.status());
        notification.setCreatedBy(creatorId);
        this.mapper.insert(notification);
        NotificationEntity persisted = notification.getId() == null ? null : this.mapper.selectById(notification.getId());
        return this.toResponse(persisted == null ? notification : persisted, false);
    }

    public NotificationResponse update(Long id, NotificationRequest request) {
        if (id == null) {
            throw this.bad("\u901a\u77e5 ID \u4e0d\u80fd\u4e3a\u7a7a");
        }
        this.requirePublicAnnouncement(id);
        NotificationFields fields = this.validate(request);
        if (this.mapper.update(id, fields.title(), fields.content(), fields.publishAt(), fields.status()) == 0) {
            throw new ResponseStatusException((HttpStatusCode)HttpStatus.NOT_FOUND, "\u901a\u77e5\u4e0d\u5b58\u5728");
        }
        NotificationEntity persisted = this.mapper.selectById(id);
        if (persisted == null) {
            throw new ResponseStatusException((HttpStatusCode)HttpStatus.NOT_FOUND, "\u901a\u77e5\u4e0d\u5b58\u5728");
        }
        return this.toResponse(persisted, false);
    }

    public void delete(Long id) {
        this.requirePublicAnnouncement(id);
        if (this.mapper.delete(id) == 0) {
            throw new ResponseStatusException((HttpStatusCode)HttpStatus.NOT_FOUND, "\u901a\u77e5\u4e0d\u5b58\u5728");
        }
    }

    private void requirePublicAnnouncement(Long id) {
        NotificationEntity notice = this.mapper.selectById(id);
        if (notice == null || notice.getRecipientUserId() != null || "\u5de5\u5355\u5df2\u89e3\u51b3".equals(notice.getTitle()) || "\u5de5\u5355\u5df2\u9a73\u56de".equals(notice.getTitle()) || notice.getLink() != null && notice.getLink().matches("^/student/tickets\\?ticketId=[0-9]+$")) {
            throw new ResponseStatusException((HttpStatusCode)HttpStatus.NOT_FOUND, "\u516c\u544a\u4e0d\u5b58\u5728");
        }
    }

    @Scheduled(fixedDelayString="${studentoj.notification.publish-interval-ms:30000}")
    public void publishDue() {
        this.mapper.publishDue(LocalDateTime.now());
    }

    private NotificationFields validate(NotificationRequest request) {
        String status;
        if (request == null || !StringUtils.hasText((String)request.title()) || !StringUtils.hasText((String)request.content())) {
            throw this.bad("\u901a\u77e5\u6807\u9898\u548c\u5185\u5bb9\u4e0d\u80fd\u4e3a\u7a7a");
        }
        String string = status = StringUtils.hasText((String)request.status()) ? request.status().trim().toUpperCase() : "PUBLISHED";
        if (!List.of("DRAFT", "SCHEDULED", "PUBLISHED").contains(status)) {
            throw this.bad("\u65e0\u6548\u7684\u901a\u77e5\u72b6\u6001");
        }
        LocalDateTime publishAt = request.publishAt();
        if ("SCHEDULED".equals(status) && publishAt == null) {
            throw this.bad("\u5b9a\u65f6\u901a\u77e5\u5fc5\u987b\u8bbe\u7f6e\u53d1\u5e03\u65f6\u95f4");
        }
        if ("PUBLISHED".equals(status) && publishAt == null) {
            publishAt = LocalDateTime.now().withNano(0);
        }
        return new NotificationFields(request.title().trim(), HtmlSanitizer.normalizeLegacyTables(request.content().trim()), publishAt, status);
    }

    private ResponseStatusException bad(String message) {
        return new ResponseStatusException((HttpStatusCode)HttpStatus.BAD_REQUEST, message);
    }

    private NotificationResponse toResponse(NotificationEntity n, boolean read) {
        return new NotificationResponse(n.getId(), n.getTitle(), n.getContent(), n.getLink(), n.getPublishAt(), n.getStatus(), n.getCreatedAt(), read);
    }

    private NotificationResponse fromMap(Map<String, Object> row) {
        NotificationEntity n = new NotificationEntity();
        n.setId(this.number(row.get("id")));
        n.setTitle((String)row.get("title"));
        n.setContent((String)row.get("content"));
        n.setLink((String)row.get("link"));
        n.setPublishAt(this.time(row.get("publishAt")));
        n.setStatus((String)row.get("status"));
        n.setCreatedAt(this.time(row.get("createdAt")));
        return this.toResponse(n, this.number(row.get("readFlag")) != null && this.number(row.get("readFlag")) > 0L);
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

    private record NotificationFields(String title, String content, LocalDateTime publishAt, String status) {
    }
}

