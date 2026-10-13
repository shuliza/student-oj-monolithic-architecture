package com.studentoj.problem.dto;

import java.util.List;

public record ProblemWindowResponse(
        List<ProblemResponse> items,
        long total,
        int offset,
        boolean hasPrevious,
        boolean hasNext
) {
}
