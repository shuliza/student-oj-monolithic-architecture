package com.studentoj.problem.dto;

import java.util.List;

public record ProblemAdminPageResponse(
        List<ProblemAdminResponse> items,
        long total,
        int page,
        int pageSize
) {
}
