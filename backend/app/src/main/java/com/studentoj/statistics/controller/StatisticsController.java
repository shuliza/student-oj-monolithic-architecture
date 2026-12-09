/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  org.springframework.format.annotation.DateTimeFormat
 *  org.springframework.format.annotation.DateTimeFormat$ISO
 *  org.springframework.web.bind.annotation.GetMapping
 *  org.springframework.web.bind.annotation.RequestMapping
 *  org.springframework.web.bind.annotation.RequestParam
 *  org.springframework.web.bind.annotation.RestController
 */
package com.studentoj.statistics.controller;

import com.studentoj.common.auth.AuthContext;
import com.studentoj.common.auth.RequireRole;
import com.studentoj.common.auth.Role;
import com.studentoj.statistics.dto.ActivityResponse;
import com.studentoj.statistics.dto.OverviewResponse;
import com.studentoj.statistics.dto.StudentCompletionResponse;
import com.studentoj.statistics.dto.StudentTodaySolvedResponse;
import com.studentoj.statistics.service.StatisticsService;
import java.time.LocalDate;
import java.util.List;
import org.springframework.format.annotation.DateTimeFormat;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

@RestController
@RequestMapping(value={"/api/statistics"})
public class StatisticsController {
    private final StatisticsService statisticsService;

    public StatisticsController(StatisticsService statisticsService) {
        this.statisticsService = statisticsService;
    }

    @GetMapping(value={"/me/overview"})
    @RequireRole(value={Role.STUDENT})
    public OverviewResponse myOverview() {
        return this.statisticsService.studentOverview(AuthContext.userId());
    }

    @GetMapping(value={"/me/activity"})
    @RequireRole(value={Role.STUDENT})
    public List<ActivityResponse> myActivity() {
        return this.statisticsService.activityForUser(AuthContext.userId());
    }

    @GetMapping(value={"/teacher/overview"})
    @RequireRole(value={Role.TEACHER})
    public OverviewResponse teacherOverview(@RequestParam(value="groupName", required=false) String groupName, @RequestParam(value="studentId", required=false) Long studentId) {
        return this.statisticsService.teacherOverview(groupName, studentId);
    }

    @GetMapping(value={"/teacher/activity"})
    @RequireRole(value={Role.TEACHER})
    public List<ActivityResponse> teacherActivity(@RequestParam(value="groupName", required=false) String groupName, @RequestParam(value="studentId", required=false) Long studentId) {
        return this.statisticsService.teacherActivity(groupName, studentId);
    }

    @GetMapping(value={"/teacher/today-solved"})
    @RequireRole(value={Role.TEACHER})
    public List<StudentTodaySolvedResponse> teacherTodaySolved(@RequestParam(value="groupName", required=false) String groupName, @RequestParam(value="studentId", required=false) Long studentId) {
        return this.statisticsService.studentTodaySolved(groupName, studentId);
    }

    @GetMapping(value={"/teacher/completion"})
    @RequireRole(value={Role.TEACHER})
    public List<StudentCompletionResponse> teacherCompletion(@RequestParam(value="startDate") @DateTimeFormat(iso=DateTimeFormat.ISO.DATE) LocalDate startDate, @RequestParam(value="endDate") @DateTimeFormat(iso=DateTimeFormat.ISO.DATE) LocalDate endDate, @RequestParam(value="groupName", required=false) String groupName, @RequestParam(value="studentId", required=false) Long studentId) {
        return this.statisticsService.studentCompletion(startDate, endDate, groupName, studentId);
    }
}

