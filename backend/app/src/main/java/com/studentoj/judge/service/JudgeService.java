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

/**
 * 单体内的判题服务：直接调用进程内的 SandboxService 执行 SQL，判题完成后同步落库并记录学生活跃度。
 */
@Service
public class JudgeService {

    private static final Logger log = LoggerFactory.getLogger(JudgeService.class);

    private final ProblemMapper problemMapper;
    private final ProblemTestcaseMapper testcaseMapper;
    private final SandboxService sandboxService;
    private final SubmissionMapper submissionMapper;
    private final ActivityRecorder activityRecorder;
    private final JudgeResultPersistence resultPersistence;

    public JudgeService(ProblemMapper problemMapper,
                        ProblemTestcaseMapper testcaseMapper,
                        SandboxService sandboxService,
                        SubmissionMapper submissionMapper,
                        ActivityRecorder activityRecorder,
                        JudgeResultPersistence resultPersistence) {
        this.problemMapper = problemMapper;
        this.testcaseMapper = testcaseMapper;
        this.sandboxService = sandboxService;
        this.submissionMapper = submissionMapper;
        this.activityRecorder = activityRecorder;
        this.resultPersistence = resultPersistence;
    }

    public JudgeResult rejudge(Long submissionId) {
        if (submissionId == null) {
            return new JudgeResult(null, "RUNTIME_ERROR", 0, 0, "提交ID不能为空");
        }
        SubmissionEntity submission = submissionMapper.selectById(submissionId);
        if (submission == null) {
            return new JudgeResult(submissionId, "RUNTIME_ERROR", 0, 0, "提交记录不存在");
        }
        return judge(new JudgeRequest(submissionId, submission.getUserId(),
                submission.getProblemId(), submission.getSqlContent()));
    }

    public JudgeResult judge(JudgeRequest request) {
        if (request == null || request.problemId() == null || request.sqlContent() == null) {
            return new JudgeResult(request == null ? null : request.submissionId(), "RUNTIME_ERROR", 0, 0, "判题请求不完整");
        }

        ProblemEntity problem = problemMapper.selectById(request.problemId());
        if (problem == null) {
            JudgeResult fail = new JudgeResult(request.submissionId(), "RUNTIME_ERROR", 0, 0, "题目不存在");
            persistIfNeeded(request, fail);
            return fail;
        }

        // Run and Submit must use the same basic dataset. Missing, repeated or
        // invalid ordinals are a configuration error, never a one-case pass.
        List<ProblemTestcaseEntity> cases = testcaseMapper.selectByProblem(problem.getId());
        if (!validThreeCases(problem, cases)) {
            JudgeResult fail = new JudgeResult(request.submissionId(), "TESTCASE_CONFIGURATION_ERROR", 0, 0,
                    "题目需要一个基础测试集和两个边界测试集，请联系教师完善测试集。");
            persistIfNeeded(request, fail);
            return fail;
        }

        List<String> initSqls = cases.stream().map(ProblemTestcaseEntity::getInitSql).toList();
        JudgeResult result = judgeAllTestcases(request, problem, initSqls);
        persistIfNeeded(request, result);
        return result;
    }

    private boolean validThreeCases(ProblemEntity problem, List<ProblemTestcaseEntity> cases) {
        if (cases == null || cases.size() != 3 || problem.getInitSql() == null) return false;
        for (int i = 0; i < 3; i++) {
            ProblemTestcaseEntity testcase = cases.get(i);
            if (testcase.getOrdinal() == null || testcase.getOrdinal() != i + 1
                    || testcase.getInitSql() == null || testcase.getInitSql().isBlank()) return false;
        }
        if (cases.stream().map(testcase -> testcase.getInitSql().trim()).distinct().count() != 3) return false;
        return problem.getInitSql().trim().equals(cases.get(0).getInitSql().trim());
    }

    private JudgeResult judgeAllTestcases(JudgeRequest request, ProblemEntity problem, List<String> initSqls) {
        int totalRuntime = 0;
        int total = initSqls.size();
        List<TestcaseResult> outcomes = new ArrayList<>(total);
        TestcaseResult firstFailure = null;
        for (int i = 0; i < total; i++) {
            SandboxExecuteResponse resp = sandboxService.execute(new SandboxExecuteRequest(
                    initSqls.get(i),
                    problem.getAnswerSql(),
                    request.sqlContent()
            ));

            TestcaseResult outcome = TestcaseResult.from(i + 1, resp);
            outcomes.add(outcome);
            totalRuntime += outcome.runtimeMs() == null ? 0 : outcome.runtimeMs();
            if (!"ACCEPTED".equals(outcome.status()) && firstFailure == null) firstFailure = outcome;
        }

        if (firstFailure != null) {
            String message = String.format("测试集 %d/3 未通过：%s", firstFailure.ordinal(), firstFailure.message());
            return new JudgeResult(request.submissionId(), firstFailure.status(), 0, totalRuntime,
                    message, List.copyOf(outcomes));
        }
        // Passing submissions deliberately carry no dataset details.
        return new JudgeResult(request.submissionId(), "ACCEPTED", 100, totalRuntime, "提交正确");
    }

    /**
     * 判题结束后同步更新提交记录并累加学生活跃度。
     */
    private void persistIfNeeded(JudgeRequest request, JudgeResult result) {
        if (request.submissionId() == null) {
            return;
        }
        try {
            resultPersistence.save(result);
        } catch (Exception e) {
            log.warn("Failed to update submission {} after judge: {}", result.submissionId(), e.getMessage());
            throw new IllegalStateException("无法保存判题结果，请稍后重试", e);
        }
        try {
            if (request.userId() != null && request.userId() > 0) {
                activityRecorder.record(result.submissionId(), request.userId(), LocalDate.now(),
                        "ACCEPTED".equals(result.status()));
            }
        } catch (Exception e) {
            log.warn("Failed to record activity for submission {}: {}", result.submissionId(), e.getMessage());
        }
    }
}
