/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  org.springframework.stereotype.Service
 *  org.springframework.transaction.annotation.Transactional
 */
package com.studentoj.judge.service;

import com.studentoj.judge.dto.JudgeResult;
import com.studentoj.judge.mapper.SubmissionMapper;
import com.studentoj.judge.service.JudgeDetailStore;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

@Service
public class JudgeResultPersistence {
    private final JudgeDetailStore details;
    private final SubmissionMapper submissions;

    public JudgeResultPersistence(JudgeDetailStore details, SubmissionMapper submissions) {
        this.details = details;
        this.submissions = submissions;
    }

    @Transactional
    public void save(JudgeResult result) {
        this.details.save(result.submissionId(), result.caseResults());
        int updated = this.submissions.updateResult(result.submissionId(), result.status(), result.score() == null ? 0 : result.score(), result.runtimeMs() == null ? 0 : result.runtimeMs(), result.message());
        if (updated != 1) {
            throw new IllegalStateException("\u63d0\u4ea4\u8bb0\u5f55\u4e0d\u5b58\u5728\uff0c\u65e0\u6cd5\u4fdd\u5b58\u5224\u9898\u7ed3\u679c");
        }
    }
}

