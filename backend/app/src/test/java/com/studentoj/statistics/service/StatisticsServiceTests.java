package com.studentoj.statistics.service;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;

import com.studentoj.statistics.dto.OverviewResponse;
import com.studentoj.statistics.dto.StudentCompletionResponse;
import com.studentoj.statistics.mapper.StatisticsMapper;
import java.sql.Date;
import java.time.LocalDate;
import java.util.List;
import java.util.Map;
import org.junit.jupiter.api.Test;
import org.springframework.web.server.ResponseStatusException;

class StatisticsServiceTests {
    @Test
    void studentOverviewUsesExplicitSubmissionSolvedAndStreakMetrics() {
        StatisticsMapper mapper = mock(StatisticsMapper.class);
        when(mapper.countSubmissionsByUser(7L)).thenReturn(6);
        when(mapper.countAcceptedByUser(7L)).thenReturn(3);
        when(mapper.countSolvedByUser(7L)).thenReturn(2);
        when(mapper.countActiveDaysByUser(7L)).thenReturn(5);
        when(mapper.countProblems()).thenReturn(20);
        when(mapper.countTodaySolvedByUser(7L)).thenReturn(1);
        when(mapper.countTodayAttemptedByUser(7L)).thenReturn(2);
        when(mapper.countTodayPassedByUser(7L)).thenReturn(1);
        when(mapper.countTodaySubmissionsByUser(7L)).thenReturn(4);
        when(mapper.selectActivityByUser(7L)).thenReturn(List.of(
                Map.of("date", Date.valueOf(LocalDate.now().minusDays(1)), "count", 1),
                Map.of("date", Date.valueOf(LocalDate.now()), "count", 2)));

        OverviewResponse result = new StatisticsService(mapper).studentOverview(7L);

        assertEquals(4, result.todaySubmissions());
        assertEquals(2, result.acceptedProblems());
        assertEquals(5, result.activeDays());
        assertEquals(2, result.streakDays());
        assertEquals(50, result.passRate());
    }

    @Test
    void studentCompletionReturnsSelectedRangeAndNormalizesFilters() {
        StatisticsMapper mapper = mock(StatisticsMapper.class);
        LocalDate startDate = LocalDate.of(2026, 9, 1);
        LocalDate endDate = LocalDate.of(2026, 9, 20);
        when(mapper.selectStudentCompletion(startDate, endDate, "数据库 1 班", 2L)).thenReturn(List.of(
                Map.of(
                        "userId", 2L,
                        "studentNo", "20260001",
                        "realName", "林同学",
                        "groupName", "数据库 1 班",
                        "completedSqlCount", 3)));

        List<StudentCompletionResponse> result = new StatisticsService(mapper).studentCompletion(
                startDate, endDate, "  数据库 1 班  ", 2L);

        assertEquals(1, result.size());
        assertEquals(startDate, result.get(0).startDate());
        assertEquals(endDate, result.get(0).endDate());
        assertEquals(3, result.get(0).completedSqlCount());
        verify(mapper).selectStudentCompletion(startDate, endDate, "数据库 1 班", 2L);
    }

    @Test
    void studentCompletionRejectsInvalidDateRanges() {
        StatisticsService service = new StatisticsService(mock(StatisticsMapper.class));

        ResponseStatusException reversed = assertThrows(ResponseStatusException.class,
                () -> service.studentCompletion(
                        LocalDate.of(2026, 9, 20), LocalDate.of(2026, 9, 1), null, null));
        assertEquals(400, reversed.getStatusCode().value());

        ResponseStatusException tooLong = assertThrows(ResponseStatusException.class,
                () -> service.studentCompletion(
                        LocalDate.of(2026, 1, 1), LocalDate.of(2027, 1, 2), null, null));
        assertEquals(400, tooLong.getStatusCode().value());
    }
}
