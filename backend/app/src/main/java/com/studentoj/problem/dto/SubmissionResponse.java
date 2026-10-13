package com.studentoj.problem.dto;

import com.studentoj.judge.dto.TestcaseResult;
import java.util.List;

public record SubmissionResponse(
        Long id,
        Long problemId,
        String problemTitle,
        Long userId,
        String userName,
        String status,
        Integer score,
        Integer runtimeMs,
        String submittedAt,
        String message,
        List<TestcaseResult> caseResults
) {
    public SubmissionResponse(Long id, Long problemId, String problemTitle, Long userId,
                              String userName, String status, Integer score, Integer runtimeMs,
                              String submittedAt, String message) {
        this(id, problemId, problemTitle, userId, userName, status, score, runtimeMs,
                submittedAt, message, List.of());
    }
}
