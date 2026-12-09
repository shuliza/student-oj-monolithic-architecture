/*
 * Decompiled with CFR 0.152.
 */
package com.studentoj.problem.dto;

import java.util.List;

public record ProblemSaveRequest(String title, String difficulty, List<String> tags, String description, String sampleInput, String sampleOutput, String answerSql, List<String> testcases, Integer status) {
}

