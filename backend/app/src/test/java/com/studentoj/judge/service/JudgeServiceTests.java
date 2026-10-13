package com.studentoj.judge.service;

import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.ArgumentMatchers.*;
import static org.mockito.Mockito.*;

import com.studentoj.judge.dto.JudgeRequest;
import com.studentoj.judge.dto.JudgeResult;
import com.studentoj.judge.entity.ProblemEntity;
import com.studentoj.judge.entity.ProblemTestcaseEntity;
import com.studentoj.judge.mapper.ProblemMapper;
import com.studentoj.judge.mapper.ProblemTestcaseMapper;
import com.studentoj.judge.mapper.SubmissionMapper;
import com.studentoj.sandbox.dto.SandboxExecuteRequest;
import com.studentoj.sandbox.dto.SandboxExecuteResponse;
import com.studentoj.sandbox.service.SandboxService;
import com.studentoj.statistics.service.ActivityRecorder;
import java.time.LocalDate;
import java.util.List;
import java.util.Map;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.mockito.ArgumentCaptor;

class JudgeServiceTests {
    private final ProblemMapper problems = mock(ProblemMapper.class);
    private final ProblemTestcaseMapper cases = mock(ProblemTestcaseMapper.class);
    private final SubmissionMapper submissions = mock(SubmissionMapper.class);
    private final SandboxService sandbox = mock(SandboxService.class);
    private final ActivityRecorder activities = mock(ActivityRecorder.class);
    private final JudgeDetailStore details = mock(JudgeDetailStore.class);
    private JudgeService judge;
    private ProblemEntity problem;
    private final JudgeRequest request = new JudgeRequest(50L, 10L, 1L, "SELECT value FROM t");

    @BeforeEach
    void setup() {
        judge = new JudgeService(problems, cases, sandbox, submissions, activities,
                new JudgeResultPersistence(details, submissions));
        problem = new ProblemEntity();
        problem.setId(1L);
        problem.setInitSql("basic");
        problem.setAnswerSql("SELECT value FROM t");
        when(problems.selectById(1L)).thenReturn(problem);
        when(cases.selectByProblem(1L)).thenReturn(List.of(testcase(1, "basic"),
                testcase(2, "boundary-one"), testcase(3, "boundary-two")));
        when(submissions.updateResult(anyLong(), anyString(), anyInt(), anyInt(), anyString())).thenReturn(1);
    }

    @Test
    void runsAllThreeAndPersistsEveryOutcomeAfterFirstFailure() {
        when(sandbox.execute(any())).thenReturn(response("WRONG_ANSWER", "999"),
                response("ACCEPTED", "1"), response("RUNTIME_ERROR", null));
        JudgeResult result = judge.judge(request);
        assertEquals("WRONG_ANSWER", result.status());
        assertEquals(0, result.score());
        assertEquals(30, result.runtimeMs());
        assertEquals(List.of("WRONG_ANSWER", "ACCEPTED", "RUNTIME_ERROR"),
                result.caseResults().stream().map(c -> c.status()).toList());
        assertEquals(List.of(1, 2, 3), result.caseResults().stream().map(c -> c.ordinal()).toList());
        assertEquals("1", result.caseResults().get(2).expectedRows().get(0).get("value"));
        ArgumentCaptor<SandboxExecuteRequest> executed = ArgumentCaptor.forClass(SandboxExecuteRequest.class);
        verify(sandbox, times(3)).execute(executed.capture());
        assertEquals(List.of("basic", "boundary-one", "boundary-two"),
                executed.getAllValues().stream().map(SandboxExecuteRequest::initSql).toList());
        verify(details).save(50L, result.caseResults());
        verify(activities).record(eq(50L), eq(10L), any(LocalDate.class), eq(false));
    }

    @Test
    void acceptedSubmissionHidesAllCaseDetailsAndDeletesPreviousFailureDetails() {
        when(sandbox.execute(any())).thenReturn(response("ACCEPTED", "1"));
        JudgeResult result = judge.judge(request);
        assertEquals("ACCEPTED", result.status());
        assertEquals(100, result.score());
        assertEquals("提交正确", result.message());
        assertTrue(result.caseResults().isEmpty());
        verify(sandbox, times(3)).execute(any());
        verify(details).save(50L, List.of());
    }

    @Test
    void aFailureInLastCaseRejectsSubmission() {
        when(sandbox.execute(any())).thenReturn(response("ACCEPTED", "1"),
                response("ACCEPTED", "1"), response("WRONG_ANSWER", "2"));
        JudgeResult result = judge.judge(request);
        assertEquals("WRONG_ANSWER", result.status());
        assertTrue(result.message().contains("3/3"));
        assertEquals(3, result.caseResults().size());
    }

    @Test
    void testcaseConfigurationFailureDoesNotShortCircuitFollowingCases() {
        when(sandbox.execute(any())).thenReturn(response("TESTCASE_CONFIGURATION_ERROR", null),
                response("ACCEPTED", "1"), response("ACCEPTED", "1"));
        JudgeResult result = judge.judge(request);
        assertEquals("TESTCASE_CONFIGURATION_ERROR", result.status());
        assertEquals(List.of("TESTCASE_CONFIGURATION_ERROR", "ACCEPTED", "ACCEPTED"),
                result.caseResults().stream().map(c -> c.status()).toList());
        verify(sandbox, times(3)).execute(any());
    }

    @Test
    void missingEdgeDatasetsCannotBecomeOneCaseAccepted() {
        when(cases.selectByProblem(1L)).thenReturn(List.of(testcase(1, "basic")));
        assertConfigurationError();
    }

    @Test
    void repeatedOrdinalsAreConfigurationError() {
        when(cases.selectByProblem(1L)).thenReturn(List.of(testcase(1, "basic"),
                testcase(2, "a"), testcase(2, "b")));
        assertConfigurationError();
    }

    @Test
    void basicDatasetMustBeSameAsRunDataset() {
        when(cases.selectByProblem(1L)).thenReturn(List.of(testcase(1, "different-basic"),
                testcase(2, "a"), testcase(3, "b")));
        assertConfigurationError();
    }

    @Test
    void failedPersistenceDoesNotReturnAnUnstoredSuccessfulResult() {
        when(sandbox.execute(any())).thenReturn(response("ACCEPTED", "1"));
        doThrow(new IllegalStateException("write failed")).when(details).save(anyLong(), anyList());
        assertThrows(IllegalStateException.class, () -> judge.judge(request));
        verifyNoInteractions(activities);
    }

    private void assertConfigurationError() {
        JudgeResult result = judge.judge(request);
        assertEquals("TESTCASE_CONFIGURATION_ERROR", result.status());
        assertTrue(result.caseResults().isEmpty());
        verifyNoInteractions(sandbox);
    }

    private ProblemTestcaseEntity testcase(int ordinal, String sql) {
        ProblemTestcaseEntity testcase = new ProblemTestcaseEntity();
        testcase.setProblemId(1L);
        testcase.setOrdinal(ordinal);
        testcase.setInitSql(sql);
        return testcase;
    }

    private SandboxExecuteResponse response(String status, String actual) {
        return new SandboxExecuteResponse(status, 10, status, "ACCEPTED".equals(status),
                actual == null ? List.of() : List.of("value"),
                actual == null ? List.of() : List.of(Map.of("value", actual)),
                List.of("value"), List.of(Map.of("value", "1")));
    }
}
