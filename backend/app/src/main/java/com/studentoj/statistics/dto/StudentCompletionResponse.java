package com.studentoj.statistics.dto;

import java.time.LocalDate;

public record StudentCompletionResponse(
        Long userId,
        String studentNo,
        String realName,
        String groupName,
        LocalDate startDate,
        LocalDate endDate,
        Integer completedSqlCount) {
}
