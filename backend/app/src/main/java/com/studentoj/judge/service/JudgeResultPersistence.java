package com.studentoj.judge.service;

import com.studentoj.judge.dto.JudgeResult;
import com.studentoj.judge.mapper.SubmissionMapper;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

/** Atomically publishes a completed result, without holding a transaction during sandbox execution. */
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
        details.save(result.submissionId(), result.caseResults());
        int updated = submissions.updateResult(result.submissionId(), result.status(),
                result.score() == null ? 0 : result.score(),
                result.runtimeMs() == null ? 0 : result.runtimeMs(), result.message());
        if (updated != 1) {
            throw new IllegalStateException("提交记录不存在，无法保存判题结果");
        }
    }
}
