/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  org.slf4j.Logger
 *  org.slf4j.LoggerFactory
 *  org.springframework.stereotype.Service
 */
package com.studentoj.judge.service;

import com.studentoj.judge.dto.JudgeRequest;
import com.studentoj.judge.dto.JudgeResult;
import com.studentoj.judge.dto.TestcaseResult;
import com.studentoj.judge.entity.ProblemEntity;
import com.studentoj.judge.entity.ProblemTestcaseEntity;
import com.studentoj.judge.entity.SubmissionEntity;
import com.studentoj.judge.mapper.ProblemMapper;
import com.studentoj.judge.mapper.ProblemTestcaseMapper;
import com.studentoj.judge.mapper.SubmissionMapper;
import com.studentoj.judge.service.JudgeResultPersistence;
import com.studentoj.sandbox.dto.SandboxExecuteRequest;
import com.studentoj.sandbox.dto.SandboxExecuteResponse;
import com.studentoj.sandbox.service.SandboxService;
import com.studentoj.statistics.service.ActivityRecorder;
import java.time.LocalDate;
import java.util.ArrayList;
import java.util.List;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.stereotype.Service;

@Service
public class JudgeService {
    private static final Logger log = LoggerFactory.getLogger(JudgeService.class);
    private final ProblemMapper problemMapper;
    private final ProblemTestcaseMapper testcaseMapper;
    private final SandboxService sandboxService;
    private final SubmissionMapper submissionMapper;
    private final ActivityRecorder activityRecorder;
    private final JudgeResultPersistence resultPersistence;

    public JudgeService(ProblemMapper problemMapper, ProblemTestcaseMapper testcaseMapper, SandboxService sandboxService, SubmissionMapper submissionMapper, ActivityRecorder activityRecorder, JudgeResultPersistence resultPersistence) {
        this.problemMapper = problemMapper;
        this.testcaseMapper = testcaseMapper;
        this.sandboxService = sandboxService;
        this.submissionMapper = submissionMapper;
        this.activityRecorder = activityRecorder;
        this.resultPersistence = resultPersistence;
    }

    public JudgeResult rejudge(Long submissionId) {
        if (submissionId == null) {
            return new JudgeResult(null, "RUNTIME_ERROR", 0, 0, "\u63d0\u4ea4ID\u4e0d\u80fd\u4e3a\u7a7a");
        }
        SubmissionEntity submission = (SubmissionEntity)this.submissionMapper.selectById(submissionId);
        if (submission == null) {
            return new JudgeResult(submissionId, "RUNTIME_ERROR", 0, 0, "\u63d0\u4ea4\u8bb0\u5f55\u4e0d\u5b58\u5728");
        }
        return this.judge(new JudgeRequest(submissionId, submission.getUserId(), submission.getProblemId(), submission.getSqlContent()));
    }

    public JudgeResult judge(JudgeRequest request) {
        if (request == null || request.problemId() == null || request.sqlContent() == null) {
            return new JudgeResult(request == null ? null : request.submissionId(), "RUNTIME_ERROR", 0, 0, "\u5224\u9898\u8bf7\u6c42\u4e0d\u5b8c\u6574");
        }
        ProblemEntity problem = (ProblemEntity)this.problemMapper.selectById(request.problemId());
        if (problem == null) {
            JudgeResult fail = new JudgeResult(request.submissionId(), "RUNTIME_ERROR", 0, 0, "\u9898\u76ee\u4e0d\u5b58\u5728");
            this.persistIfNeeded(request, fail);
            return fail;
        }
        List<ProblemTestcaseEntity> cases = this.testcaseMapper.selectByProblem(problem.getId());
        if (!this.validThreeCases(problem, cases)) {
            JudgeResult fail = new JudgeResult(request.submissionId(), "TESTCASE_CONFIGURATION_ERROR", 0, 0, "\u9898\u76ee\u9700\u8981\u4e00\u4e2a\u57fa\u7840\u6d4b\u8bd5\u96c6\u548c\u4e24\u4e2a\u8fb9\u754c\u6d4b\u8bd5\u96c6\uff0c\u8bf7\u8054\u7cfb\u6559\u5e08\u5b8c\u5584\u6d4b\u8bd5\u96c6\u3002");
            this.persistIfNeeded(request, fail);
            return fail;
        }
        List<String> initSqls = cases.stream().map(ProblemTestcaseEntity::getInitSql).toList();
        JudgeResult result = this.judgeAllTestcases(request, problem, initSqls);
        this.persistIfNeeded(request, result);
        return result;
    }

    private boolean validThreeCases(ProblemEntity problem, List<ProblemTestcaseEntity> cases) {
        if (cases == null || cases.size() != 3 || problem.getInitSql() == null) {
            return false;
        }
        for (int i = 0; i < 3; ++i) {
            ProblemTestcaseEntity testcase2 = cases.get(i);
            if (testcase2.getOrdinal() != null && testcase2.getOrdinal() == i + 1 && testcase2.getInitSql() != null && !testcase2.getInitSql().isBlank()) continue;
            return false;
        }
        if (cases.stream().map(testcase -> testcase.getInitSql().trim()).distinct().count() != 3L) {
            return false;
        }
        return problem.getInitSql().trim().equals(cases.get(0).getInitSql().trim());
    }

    private JudgeResult judgeAllTestcases(JudgeRequest request, ProblemEntity problem, List<String> initSqls) {
        int totalRuntime = 0;
        int total = initSqls.size();
        ArrayList<TestcaseResult> outcomes = new ArrayList<TestcaseResult>(total);
        TestcaseResult firstFailure = null;
        for (int i = 0; i < total; ++i) {
            SandboxExecuteResponse resp = this.sandboxService.execute(new SandboxExecuteRequest(initSqls.get(i), problem.getAnswerSql(), request.sqlContent()));
            TestcaseResult outcome = TestcaseResult.from(i + 1, resp);
            outcomes.add(outcome);
            totalRuntime += outcome.runtimeMs() == null ? 0 : outcome.runtimeMs();
            if ("ACCEPTED".equals(outcome.status()) || firstFailure != null) continue;
            firstFailure = outcome;
        }
        if (firstFailure != null) {
            String message = String.format("\u6d4b\u8bd5\u96c6 %d/3 \u672a\u901a\u8fc7\uff1a%s", firstFailure.ordinal(), firstFailure.message());
            return new JudgeResult(request.submissionId(), firstFailure.status(), 0, totalRuntime, message, List.copyOf(outcomes));
        }
        return new JudgeResult(request.submissionId(), "ACCEPTED", 100, totalRuntime, "\u63d0\u4ea4\u6b63\u786e");
    }

    private void persistIfNeeded(JudgeRequest request, JudgeResult result) {
        if (request.submissionId() == null) {
            return;
        }
        try {
            this.resultPersistence.save(result);
        }
        catch (Exception e) {
            log.warn("Failed to update submission {} after judge: {}", (Object)result.submissionId(), (Object)e.getMessage());
            throw new IllegalStateException("\u65e0\u6cd5\u4fdd\u5b58\u5224\u9898\u7ed3\u679c\uff0c\u8bf7\u7a0d\u540e\u91cd\u8bd5", e);
        }
        try {
            if (request.userId() != null && request.userId() > 0L) {
                this.activityRecorder.record(result.submissionId(), request.userId(), LocalDate.now(), "ACCEPTED".equals(result.status()));
            }
        }
        catch (Exception e) {
            log.warn("Failed to record activity for submission {}: {}", (Object)result.submissionId(), (Object)e.getMessage());
        }
    }
}

