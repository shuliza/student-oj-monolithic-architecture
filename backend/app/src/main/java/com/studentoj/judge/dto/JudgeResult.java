package com.studentoj.judge.dto;

import java.util.List;

public record JudgeResult(Long submissionId, String status, Integer score, Integer runtimeMs,
                          String message, List<TestcaseResult> caseResults) {
    public JudgeResult(Long submissionId, String status, Integer score, Integer runtimeMs, String message) {
        this(submissionId, status, score, runtimeMs, message, List.of());
    }
}
