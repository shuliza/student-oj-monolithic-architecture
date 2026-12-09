/*
 * Decompiled with CFR 0.152.
 */
package com.studentoj.leetcodecrawler.client;

import com.studentoj.leetcodecrawler.dto.LeetCodeProblemDetail;
import com.studentoj.leetcodecrawler.dto.LeetCodeProblemSummary;
import java.util.List;

public interface LeetCodeClient {
    public List<LeetCodeProblemSummary> fetchDatabaseProblems();

    public LeetCodeProblemDetail fetchProblemDetail(String var1);
}

