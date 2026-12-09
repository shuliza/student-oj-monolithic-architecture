/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  org.springframework.http.HttpStatus
 *  org.springframework.http.HttpStatusCode
 *  org.springframework.stereotype.Service
 *  org.springframework.web.server.ResponseStatusException
 */
package com.studentoj.statistics.service;

import com.studentoj.statistics.dto.ActivityResponse;
import com.studentoj.statistics.dto.OverviewResponse;
import com.studentoj.statistics.dto.StudentCompletionResponse;
import com.studentoj.statistics.dto.StudentTodaySolvedResponse;
import com.studentoj.statistics.mapper.StatisticsMapper;
import java.sql.Date;
import java.time.LocalDate;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.function.Supplier;
import java.util.stream.Collectors;
import org.springframework.http.HttpStatus;
import org.springframework.http.HttpStatusCode;
import org.springframework.stereotype.Service;
import org.springframework.web.server.ResponseStatusException;

@Service
public class StatisticsService {
    private final StatisticsMapper statisticsMapper;

    public StatisticsService(StatisticsMapper statisticsMapper) {
        this.statisticsMapper = statisticsMapper;
    }

    public OverviewResponse overview() {
        int students = this.safeCount(() -> this.statisticsMapper.countStudents());
        int problems = this.safeCount(() -> this.statisticsMapper.countProblems());
        int subs = this.safeCount(() -> this.statisticsMapper.countSubmissions());
        int accepted = this.safeCount(() -> this.statisticsMapper.countAccepted());
        int days = this.safeCount(() -> this.statisticsMapper.countActiveDays());
        int passRate = subs == 0 ? 0 : (int)Math.round((double)accepted * 100.0 / (double)subs);
        int todaySolved = this.safeCount(() -> this.statisticsMapper.countTodaySolved());
        int todayAttempted = this.safeCount(() -> this.statisticsMapper.countTodayAttempted());
        int todayPassed = this.safeCount(() -> this.statisticsMapper.countTodayPassed());
        int todaySubmissions = this.safeCount(() -> this.statisticsMapper.countTodaySubmissions());
        return new OverviewResponse(students, problems, subs, passRate, days, todaySolved, todayAttempted, todayPassed, todaySubmissions, accepted, this.currentStreak(this.activity()));
    }

    public OverviewResponse teacherOverview(String groupName, Long studentId) {
        if (studentId != null && studentId > 0L) {
            int subs = this.safeCount(() -> this.statisticsMapper.countSubmissionsByUser(studentId));
            int accepted = this.safeCount(() -> this.statisticsMapper.countAcceptedByUser(studentId));
            int days = this.safeCount(() -> this.statisticsMapper.countActiveDaysByUser(studentId));
            int passRate = subs == 0 ? 0 : (int)Math.round((double)accepted * 100.0 / (double)subs);
            int todaySolved = this.safeCount(() -> this.statisticsMapper.countTodaySolvedByUser(studentId));
            int todayAttempted = this.safeCount(() -> this.statisticsMapper.countTodayAttemptedByUser(studentId));
            int todayPassed = this.safeCount(() -> this.statisticsMapper.countTodayPassedByUser(studentId));
            int todaySubmissions = this.safeCount(() -> this.statisticsMapper.countTodaySubmissionsByUser(studentId));
            int solved = this.safeCount(() -> this.statisticsMapper.countSolvedByUser(studentId));
            return new OverviewResponse(1, this.safeCount(this.statisticsMapper::countProblems), subs, passRate, days, todaySolved, todayAttempted, todayPassed, todaySubmissions, solved, this.currentStreak(this.activityForUser(studentId)));
        }
        if (groupName != null && !groupName.isBlank()) {
            String normalizedGroupName = groupName.trim();
            int students = this.safeCount(() -> this.statisticsMapper.countStudentsByGroupName(normalizedGroupName));
            int subs = this.safeCount(() -> this.statisticsMapper.countSubmissionsByGroupName(normalizedGroupName));
            int accepted = this.safeCount(() -> this.statisticsMapper.countAcceptedByGroupName(normalizedGroupName));
            int days = this.safeCount(() -> this.statisticsMapper.countActiveDaysByGroupName(normalizedGroupName));
            int passRate = subs == 0 ? 0 : (int)Math.round((double)accepted * 100.0 / (double)subs);
            int todaySolved = this.safeCount(() -> this.statisticsMapper.countTodaySolvedByGroupName(normalizedGroupName));
            int todayAttempted = this.safeCount(() -> this.statisticsMapper.countTodayAttemptedByGroupName(normalizedGroupName));
            int todayPassed = this.safeCount(() -> this.statisticsMapper.countTodayPassedByGroupName(normalizedGroupName));
            int todaySubmissions = this.safeCount(() -> this.statisticsMapper.countTodaySubmissionsByGroupName(normalizedGroupName));
            return new OverviewResponse(students, this.safeCount(this.statisticsMapper::countProblems), subs, passRate, days, todaySolved, todayAttempted, todayPassed, todaySubmissions, accepted, this.currentStreak(this.teacherActivity(normalizedGroupName, null)));
        }
        return this.overview();
    }

    public OverviewResponse studentOverview(Long userId) {
        if (userId == null || userId <= 0L) {
            return this.overview();
        }
        int subs = this.safeCount(() -> this.statisticsMapper.countSubmissionsByUser(userId));
        int accepted = this.safeCount(() -> this.statisticsMapper.countAcceptedByUser(userId));
        int solved = this.safeCount(() -> this.statisticsMapper.countSolvedByUser(userId));
        int days = this.safeCount(() -> this.statisticsMapper.countActiveDaysByUser(userId));
        int passRate = subs == 0 ? 0 : (int)Math.round((double)accepted * 100.0 / (double)subs);
        int todaySolved = this.safeCount(() -> this.statisticsMapper.countTodaySolvedByUser(userId));
        int todayAttempted = this.safeCount(() -> this.statisticsMapper.countTodayAttemptedByUser(userId));
        int todayPassed = this.safeCount(() -> this.statisticsMapper.countTodayPassedByUser(userId));
        int todaySubmissions = this.safeCount(() -> this.statisticsMapper.countTodaySubmissionsByUser(userId));
        return new OverviewResponse(0, this.safeCount(this.statisticsMapper::countProblems), subs, passRate, days, todaySolved, todayAttempted, todayPassed, todaySubmissions, solved, this.currentStreak(this.activityForUser(userId)));
    }

    public List<ActivityResponse> activity() {
        List<Map<String, Object>> rows;
        try {
            rows = this.statisticsMapper.selectActivityAggregate();
        }
        catch (Exception e) {
            rows = List.of();
        }
        return rows.stream().map(this::toActivity).toList();
    }

    public List<ActivityResponse> teacherActivity(String groupName, Long studentId) {
        if (studentId != null && studentId > 0L) {
            return this.activityForUser(studentId);
        }
        if (groupName != null && !groupName.isBlank()) {
            List<Map<String, Object>> rows;
            try {
                rows = this.statisticsMapper.selectActivityByGroupName(groupName.trim());
            }
            catch (Exception e) {
                rows = List.of();
            }
            return rows.stream().map(this::toActivity).toList();
        }
        return this.activity();
    }

    public List<StudentTodaySolvedResponse> studentTodaySolved(String groupName, Long studentId) {
        List<Map<String, Object>> rows;
        String normalizedGroupName = groupName == null || groupName.isBlank() ? null : groupName.trim();
        Long normalizedStudentId = studentId == null || studentId <= 0L ? null : studentId;
        try {
            rows = this.statisticsMapper.selectStudentTodaySolved(normalizedGroupName, normalizedStudentId);
        }
        catch (Exception e) {
            rows = List.of();
        }
        return rows.stream().map(this::toStudentTodaySolved).toList();
    }

    public List<StudentCompletionResponse> studentCompletion(LocalDate startDate, LocalDate endDate, String groupName, Long studentId) {
        if (startDate == null || endDate == null) {
            throw new ResponseStatusException((HttpStatusCode)HttpStatus.BAD_REQUEST, "\u8bf7\u9009\u62e9\u7edf\u8ba1\u5f00\u59cb\u65e5\u671f\u548c\u7ed3\u675f\u65e5\u671f");
        }
        if (startDate.isAfter(endDate)) {
            throw new ResponseStatusException((HttpStatusCode)HttpStatus.BAD_REQUEST, "\u5f00\u59cb\u65e5\u671f\u4e0d\u80fd\u665a\u4e8e\u7ed3\u675f\u65e5\u671f");
        }
        if (startDate.plusYears(1L).isBefore(endDate)) {
            throw new ResponseStatusException((HttpStatusCode)HttpStatus.BAD_REQUEST, "\u5355\u6b21\u7edf\u8ba1\u8303\u56f4\u4e0d\u80fd\u8d85\u8fc7\u4e00\u5e74");
        }
        String normalizedGroupName = groupName == null || groupName.isBlank() ? null : groupName.trim();
        Long normalizedStudentId = studentId == null || studentId <= 0L ? null : studentId;
        return this.statisticsMapper.selectStudentCompletion(startDate, endDate, normalizedGroupName, normalizedStudentId).stream().map(row -> this.toStudentCompletion((Map<String, Object>)row, startDate, endDate)).toList();
    }

    public List<ActivityResponse> activityForUser(Long userId) {
        List<Map<String, Object>> rows;
        if (userId == null || userId <= 0L) {
            return this.activity();
        }
        try {
            rows = this.statisticsMapper.selectActivityByUser(userId);
        }
        catch (Exception e) {
            rows = List.of();
        }
        return rows.stream().map(this::toActivity).toList();
    }

    private ActivityResponse toActivity(Map<String, Object> row) {
        LocalDate date;
        Object dateObj = row.get("date");
        if (dateObj instanceof LocalDate) {
            LocalDate ld;
            date = ld = (LocalDate)dateObj;
        } else if (dateObj instanceof Date) {
            Date d = (Date)dateObj;
            date = d.toLocalDate();
        } else {
            date = LocalDate.now();
        }
        Object countObj = row.get("count");
        int count = countObj == null ? 0 : ((Number)countObj).intValue();
        return new ActivityResponse(date, count);
    }

    private StudentTodaySolvedResponse toStudentTodaySolved(Map<String, Object> row) {
        return new StudentTodaySolvedResponse(row.get("userId") == null ? null : Long.valueOf(((Number)row.get("userId")).longValue()), (String)row.get("studentNo"), (String)row.get("realName"), (String)row.get("groupName"), row.get("todaySolved") == null ? 0 : ((Number)row.get("todaySolved")).intValue());
    }

    private StudentCompletionResponse toStudentCompletion(Map<String, Object> row, LocalDate startDate, LocalDate endDate) {
        return new StudentCompletionResponse(row.get("userId") == null ? null : Long.valueOf(((Number)row.get("userId")).longValue()), (String)row.get("studentNo"), (String)row.get("realName"), (String)row.get("groupName"), startDate, endDate, row.get("completedSqlCount") == null ? 0 : ((Number)row.get("completedSqlCount")).intValue());
    }

    private int safeCount(Supplier<Integer> supplier) {
        try {
            Integer v = supplier.get();
            return v == null ? 0 : v;
        }
        catch (Exception e) {
            return 0;
        }
    }

    private int currentStreak(List<ActivityResponse> activity) {
        Set activeDates = activity.stream().filter(item -> item.count() != null && item.count() > 0).map(ActivityResponse::date).collect(Collectors.toSet());
        int streak = 0;
        LocalDate cursor = LocalDate.now();
        while (activeDates.contains(cursor)) {
            ++streak;
            cursor = cursor.minusDays(1L);
        }
        return streak;
    }
}

