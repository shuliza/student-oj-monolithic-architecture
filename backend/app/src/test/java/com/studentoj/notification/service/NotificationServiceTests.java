package com.studentoj.notification.service;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.doAnswer;
import static org.mockito.Mockito.when;
import static org.mockito.Mockito.never;

import com.studentoj.notification.entity.NotificationEntity;
import com.studentoj.notification.mapper.NotificationMapper;
import java.time.LocalDateTime;
import java.util.List;
import org.junit.jupiter.api.Test;

class NotificationServiceTests {
    @Test
    void anotherStudentCannotMarkAPrivateTicketNoticeRead() {
        NotificationMapper mapper = mock(NotificationMapper.class);
        when(mapper.countVisibleById(org.mockito.ArgumentMatchers.eq(18L),
                org.mockito.ArgumentMatchers.eq(42L), any())).thenReturn(0);

        var error = assertThrows(org.springframework.web.server.ResponseStatusException.class,
                () -> new NotificationService(mapper).markRead(18L, 42L));

        assertEquals(404, error.getStatusCode().value());
        verify(mapper, never()).markRead(18L, 42L);
    }

    @Test
    void recipientCanMarkOwnNoticeRead() {
        NotificationMapper mapper = mock(NotificationMapper.class);
        when(mapper.countVisibleById(org.mockito.ArgumentMatchers.eq(17L),
                org.mockito.ArgumentMatchers.eq(42L), any())).thenReturn(1);
        new NotificationService(mapper).markRead(17L, 42L);
        verify(mapper).markRead(17L, 42L);
    }

    @Test
    void privateTicketNoticeCannotBeEditedAsAPublicAnnouncement() {
        NotificationMapper mapper = mock(NotificationMapper.class);
        NotificationEntity notice = notification(42L, "工单已解决");
        notice.setRecipientUserId(17L);
        when(mapper.selectById(42L)).thenReturn(notice);
        var service = new NotificationService(mapper);
        assertThrows(org.springframework.web.server.ResponseStatusException.class,
                () -> service.update(42L, new com.studentoj.notification.dto.NotificationRequest("公告", "内容", null, "PUBLISHED")));
        assertThrows(org.springframework.web.server.ResponseStatusException.class, () -> service.delete(42L));
        verify(mapper, never()).delete(42L);
    }

    @Test
    void ticketStatusNotificationsArePrivateAndLinkToTheTicket() {
        NotificationMapper mapper = mock(NotificationMapper.class);

        new NotificationService(mapper).createTicketStatusNotification(17L, 42L, "RESOLVED", 5L);

        org.mockito.ArgumentCaptor<NotificationEntity> captor = org.mockito.ArgumentCaptor.forClass(NotificationEntity.class);
        verify(mapper).insert(captor.capture());
        NotificationEntity notification = captor.getValue();
        assertEquals("感谢，你提交的工单 #42 已被解决了", notification.getContent());
        assertEquals("/student/tickets?ticketId=42", notification.getLink());
        assertEquals(17L, notification.getRecipientUserId());
        assertEquals("PUBLISHED", notification.getStatus());
    }

    @Test
    void rejectedTicketStatusUsesActionableNotice() {
        NotificationMapper mapper = mock(NotificationMapper.class);

        new NotificationService(mapper).createTicketStatusNotification(17L, 43L, "REJECTED", 5L);

        org.mockito.ArgumentCaptor<NotificationEntity> captor = org.mockito.ArgumentCaptor.forClass(NotificationEntity.class);
        verify(mapper).insert(captor.capture());
        assertEquals("你提交的工单 #43 已被驳回，请查看处理说明", captor.getValue().getContent());
    }

    @Test
    void createReturnsTheNotificationThatWasInserted() {
        NotificationMapper mapper = mock(NotificationMapper.class);
        NotificationEntity created = notification(9L, "created");
        doAnswer(invocation -> {
            NotificationEntity inserted = invocation.getArgument(0);
            inserted.setId(9L);
            return 1;
        }).when(mapper).insert(org.mockito.ArgumentMatchers.any(NotificationEntity.class));
        when(mapper.selectById(9L)).thenReturn(created);

        NotificationService service = new NotificationService(mapper);

        var response = service.create(
                new com.studentoj.notification.dto.NotificationRequest(
                        "created", "content", null, "PUBLISHED"),
                1L);

        assertEquals(9L, response.id());
        assertEquals("created", response.title());
    }

    private static NotificationEntity notification(Long id, String title) {
        NotificationEntity entity = new NotificationEntity();
        entity.setId(id);
        entity.setTitle(title);
        entity.setContent("content");
        entity.setStatus("PUBLISHED");
        entity.setPublishAt(LocalDateTime.now());
        return entity;
    }
}
