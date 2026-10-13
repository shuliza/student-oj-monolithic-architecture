package com.studentoj.ticket.service;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.Mockito.doAnswer;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;

import com.studentoj.ticket.entity.TicketAttachmentEntity;
import com.studentoj.ticket.entity.TicketEntity;
import com.studentoj.ticket.mapper.TicketMapper;
import com.studentoj.notification.service.NotificationService;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import org.junit.jupiter.api.Test;
import org.springframework.web.server.ResponseStatusException;

class TicketServiceTests {
    @Test
    void creationDefaultsToSuggestionAndStoresDescriptionAsPlainText() {
        TicketMapper mapper = mock(TicketMapper.class);
        TicketEntity inserted = new TicketEntity();
        inserted.setStudentId(17L);
        inserted.setTitle("Rendering issue");
        inserted.setSeverity("SUGGESTION");
        inserted.setContent("**not markdown**\nline two");
        inserted.setOriginalContent("**not markdown**\nline two");
        inserted.setStatus(TicketService.UNREVIEWED);
        doAnswer(invocation -> {
            ((TicketEntity) invocation.getArgument(0)).setId(44L);
            return 1;
        }).when(mapper).insert(any(TicketEntity.class));
        when(mapper.selectById(44L)).thenReturn(inserted);
        when(mapper.selectRow(44L)).thenReturn(row(44L, 17L, "SUGGESTION", TicketService.UNREVIEWED, "**not markdown**\nline two"));
        when(mapper.selectAttachments(44L)).thenReturn(List.of());
        when(mapper.selectHistory(44L)).thenReturn(List.of());
        when(mapper.selectEditHistory(44L)).thenReturn(List.of());

        var response = new TicketService(mapper, "/tmp/student-oj-ticket-tests").create(17L, "Rendering issue", null, "**not markdown**\nline two", List.of());

        assertEquals("SUGGESTION", response.severity());
        assertEquals(TicketService.UNREVIEWED, response.status());
        assertEquals("**not markdown**\nline two", response.content());
        assertEquals("**not markdown**\nline two", response.originalContent());
        verify(mapper).insertHistory(44L, null, TicketService.UNREVIEWED, 17L, "学生提交工单");
    }

    @Test
    void teacherStatusAndDescriptionChangesAreRecordedInHistory() {
        TicketMapper mapper = mock(TicketMapper.class);
        NotificationService notifications = mock(NotificationService.class);
        TicketEntity old = new TicketEntity();
        old.setId(9L);
        old.setStudentId(3L);
        old.setStatus(TicketService.UNREVIEWED);
        old.setHandlingDescription("");
        when(mapper.selectById(9L)).thenReturn(old);
        when(mapper.selectRow(9L)).thenReturn(row(9L, 3L, "SEVERE", TicketService.IN_PROGRESS, "editor blank"));
        when(mapper.selectAttachments(9L)).thenReturn(List.of());
        when(mapper.selectHistory(9L)).thenReturn(List.of());
        when(mapper.selectEditHistory(9L)).thenReturn(List.of());

        var response = new TicketService(mapper, "/tmp/student-oj-ticket-tests", notifications)
                .updateStatus(9L, 5L, TicketService.IN_PROGRESS, "Reproduced; investigating");

        assertEquals(TicketService.IN_PROGRESS, response.status());
        verify(mapper).updateStatus(org.mockito.ArgumentMatchers.eq(9L), org.mockito.ArgumentMatchers.eq(TicketService.IN_PROGRESS),
                org.mockito.ArgumentMatchers.eq(5L), org.mockito.ArgumentMatchers.eq("Reproduced; investigating"), any());
        verify(mapper).insertHistory(9L, TicketService.UNREVIEWED, TicketService.IN_PROGRESS, 5L, "Reproduced; investigating");
    }

    @Test
    void plannedTicketCanBeResolvedAndNotifiesItsStudentOnce() {
        TicketMapper mapper = mock(TicketMapper.class);
        NotificationService notifications = mock(NotificationService.class);
        TicketEntity planned = new TicketEntity();
        planned.setId(40L);
        planned.setStudentId(17L);
        planned.setStatus(TicketService.PLANNED);
        planned.setHandlingDescription("安排修复");
        when(mapper.selectById(40L)).thenReturn(planned);
        when(mapper.selectRow(40L)).thenReturn(row(40L, 17L, "SUGGESTION", TicketService.RESOLVED, "已修复"));
        when(mapper.selectAttachments(40L)).thenReturn(List.of());
        when(mapper.selectHistory(40L)).thenReturn(List.of());
        when(mapper.selectEditHistory(40L)).thenReturn(List.of());

        var response = new TicketService(mapper, "/tmp/student-oj-ticket-tests", notifications)
                .updateStatus(40L, 5L, TicketService.RESOLVED, "已修复");

        assertEquals(TicketService.RESOLVED, response.status());
        verify(mapper).updateStatus(org.mockito.ArgumentMatchers.eq(40L), org.mockito.ArgumentMatchers.eq(TicketService.RESOLVED),
                org.mockito.ArgumentMatchers.eq(5L), org.mockito.ArgumentMatchers.eq("已修复"), any());
        verify(notifications).createTicketStatusNotification(17L, 40L, TicketService.RESOLVED, 5L);
    }

    @Test
    void resolvedTicketCannotReturnToAnActiveState() {
        TicketMapper mapper = mock(TicketMapper.class);
        TicketEntity resolved = new TicketEntity();
        resolved.setId(41L);
        resolved.setStatus(TicketService.RESOLVED);
        when(mapper.selectById(41L)).thenReturn(resolved);

        ResponseStatusException error = assertThrows(ResponseStatusException.class,
                () -> new TicketService(mapper, "/tmp/student-oj-ticket-tests")
                        .updateStatus(41L, 5L, TicketService.IN_PROGRESS, "reopen"));

        assertEquals(400, error.getStatusCode().value());
    }

    @Test
    void studentCannotDownloadAnotherStudentsAttachment() {
        TicketMapper mapper = mock(TicketMapper.class);
        TicketAttachmentEntity attachment = new TicketAttachmentEntity();
        attachment.setId(12L);
        attachment.setTicketId(8L);
        when(mapper.selectAttachment(12L)).thenReturn(attachment);
        TicketEntity ticket = new TicketEntity();
        ticket.setId(8L);
        ticket.setStudentId(99L);
        when(mapper.selectById(8L)).thenReturn(ticket);

        ResponseStatusException error = assertThrows(ResponseStatusException.class,
                () -> new TicketService(mapper, "/tmp/student-oj-ticket-tests").downloadAttachment(21L, false, 8L, 12L));

        assertEquals(403, error.getStatusCode().value());
    }

    @Test
    void rejectedTicketCannotReturnToAnActiveState() {
        TicketMapper mapper = mock(TicketMapper.class);
        TicketEntity rejected = new TicketEntity();
        rejected.setId(29L);
        rejected.setStatus(TicketService.REJECTED);
        when(mapper.selectById(29L)).thenReturn(rejected);

        ResponseStatusException error = assertThrows(ResponseStatusException.class,
                () -> new TicketService(mapper, "/tmp/student-oj-ticket-tests")
                        .updateStatus(29L, 5L, TicketService.IN_PROGRESS, "reopen"));

        assertEquals(400, error.getStatusCode().value());
    }

    @Test
    void teacherCanReviseOriginalDescriptionAndTheChangeIsRecorded() {
        TicketMapper mapper = mock(TicketMapper.class);
        TicketEntity existing = new TicketEntity();
        existing.setId(31L);
        existing.setStatus(TicketService.PLANNED);
        existing.setTitle("Ticket title");
        existing.setSeverity("MODERATE");
        existing.setContent("old text");
        existing.setOriginalContent("student original");
        when(mapper.selectById(31L)).thenReturn(existing);
        Map<String, Object> updatedRow = row(31L, 3L, "MODERATE", TicketService.PLANNED, "<b>new plain text</b>");
        updatedRow.put("originalContent", "student original");
        when(mapper.selectRow(31L)).thenReturn(updatedRow);
        when(mapper.selectAttachments(31L)).thenReturn(List.of());
        when(mapper.selectHistory(31L)).thenReturn(List.of());
        when(mapper.selectEditHistory(31L)).thenReturn(List.of());

        var response = new TicketService(mapper, "/tmp/student-oj-ticket-tests")
                .updateDescription(31L, 5L, "<b>new plain text</b>");

        assertEquals("<b>new plain text</b>", response.content());
        assertEquals("student original", response.originalContent());
        verify(mapper).updateTicketFields(31L, "Ticket title", "MODERATE", "<b>new plain text</b>");
        verify(mapper).insertEditHistory(31L, 5L, "Ticket title", "Ticket title", "MODERATE", "MODERATE",
                "old text", "<b>new plain text</b>");
        verify(mapper).insertHistory(31L, TicketService.PLANNED, TicketService.PLANNED, 5L, "教师编辑工单信息");
    }

    @Test
    void teacherListSupportsStudentNumberGroupAndStudentStatusFilters() {
        TicketMapper mapper = mock(TicketMapper.class);
        when(mapper.countForTeacher(TicketService.UNREVIEWED, "SEVERE", "ACTIVE", "2026级一班", "2026001")).thenReturn(0L);

        var result = new TicketService(mapper, "/tmp/student-oj-ticket-tests")
                .teacherPage(1, 15, "UNREVIEWED", "SEVERE", "active", " 2026级一班 ", "2026001");

        assertEquals(0, result.total());
        verify(mapper).countForTeacher(TicketService.UNREVIEWED, "SEVERE", "ACTIVE", "2026级一班", "2026001");
    }

    @Test
    void originalDescriptionRemainsUnchangedAcrossTeacherEdits() {
        TicketMapper mapper = mock(TicketMapper.class);
        TicketEntity existing = new TicketEntity();
        existing.setId(35L);
        existing.setStatus(TicketService.UNREVIEWED);
        existing.setTitle("Old title");
        existing.setSeverity("SUGGESTION");
        existing.setContent("First student description");
        existing.setOriginalContent("First student description");
        when(mapper.selectById(35L)).thenReturn(existing);
        Map<String, Object> updatedRow = row(35L, 3L, "SEVERE", TicketService.UNREVIEWED, "Revised description");
        updatedRow.put("title", "Revised title");
        updatedRow.put("originalContent", "First student description");
        when(mapper.selectRow(35L)).thenReturn(updatedRow);
        when(mapper.selectAttachments(35L)).thenReturn(List.of());
        when(mapper.selectHistory(35L)).thenReturn(List.of());
        when(mapper.selectEditHistory(35L)).thenReturn(List.of());

        var response = new TicketService(mapper, "/tmp/student-oj-ticket-tests")
                .updateTicket(35L, 5L, "Revised title", "Revised description", "SEVERE");

        assertEquals("First student description", response.originalContent());
        assertEquals("Revised description", response.content());
        verify(mapper).insertEditHistory(35L, 5L, "Old title", "Revised title", "SUGGESTION", "SEVERE",
                "First student description", "Revised description");
    }

    private Map<String, Object> row(Long id, Long studentId, String severity, String status, String content) {
        Map<String, Object> row = new HashMap<>();
        row.put("id", id);
        row.put("studentId", studentId);
        row.put("studentName", "Student");
        row.put("studentUsername", "student");
        row.put("title", "Ticket");
        row.put("severity", severity);
        row.put("status", status);
        row.put("content", content);
        row.put("originalContent", content);
        row.put("handlingDescription", "");
        return row;
    }
}
