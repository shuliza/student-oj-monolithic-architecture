package com.studentoj.judge.service;

import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.ArgumentMatchers.*;
import static org.mockito.Mockito.*;

import com.fasterxml.jackson.databind.ObjectMapper;
import com.studentoj.judge.dto.JudgeRequest;
import com.studentoj.judge.dto.TestcaseResult;
import com.studentoj.judge.entity.ProblemEntity;
import com.studentoj.judge.entity.ProblemTestcaseEntity;
import com.studentoj.judge.entity.SubmissionEntity;
import com.studentoj.judge.mapper.JudgeDetailMapper;
import com.studentoj.judge.mapper.ProblemMapper;
import com.studentoj.judge.mapper.ProblemTestcaseMapper;
import com.studentoj.judge.mapper.SubmissionMapper;
import com.studentoj.sandbox.dto.SandboxExecuteResponse;
import com.studentoj.sandbox.service.SandboxService;
import com.studentoj.statistics.service.ActivityRecorder;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import org.junit.jupiter.api.Test;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.jdbc.datasource.DriverManagerDataSource;
import org.springframework.jdbc.datasource.DataSourceTransactionManager;
import org.springframework.aop.framework.ProxyFactory;
import org.springframework.transaction.annotation.AnnotationTransactionAttributeSource;
import org.springframework.transaction.interceptor.TransactionInterceptor;

class JudgePersistenceIntegrationTests {
    @Test
    void unsuccessfulRejudgeKeepsPreviousFailureStatusAndCaseDetails() {
        var source = new DriverManagerDataSource("jdbc:h2:mem:judge_" + UUID.randomUUID()
                + ";MODE=MySQL;DB_CLOSE_DELAY=-1", "sa", "");
        var jdbc = new JdbcTemplate(source);
        jdbc.execute("CREATE TABLE submission(id BIGINT PRIMARY KEY,status VARCHAR(40),"
                + "CHECK(status <> 'ACCEPTED'))");
        jdbc.execute("CREATE TABLE submission_judge_detail(submission_id BIGINT PRIMARY KEY,result_json CLOB)");
        jdbc.update("INSERT INTO submission VALUES(50,'WRONG_ANSWER')");
        var detailMapper = mock(JudgeDetailMapper.class);
        doAnswer(call -> { jdbc.update("DELETE FROM submission_judge_detail WHERE submission_id=?", call.<Long>getArgument(0));
            return null; }).when(detailMapper).delete(anyLong());
        doAnswer(call -> { jdbc.update("INSERT INTO submission_judge_detail VALUES(?,?)",
            call.<Long>getArgument(0), call.<String>getArgument(1)); return null; }).when(detailMapper).save(anyLong(), anyString());
        when(detailMapper.select(anyLong())).thenAnswer(call -> jdbc.queryForObject(
                "SELECT result_json FROM submission_judge_detail WHERE submission_id=?", String.class, call.<Long>getArgument(0)));
        var details = new JudgeDetailStore(detailMapper, new ObjectMapper());
        var previousCases = List.of(new TestcaseResult(1, "basic", "WRONG_ANSWER", 1, "old failure", false,
                List.of("value"), List.of(Map.of("value", "9")), List.of("value"), List.of(Map.of("value", "1"))));
        details.save(50L, previousCases);
        var submissions = mock(SubmissionMapper.class);
        when(submissions.updateResult(anyLong(), anyString(), anyInt(), anyInt(), anyString())).thenAnswer(call ->
                jdbc.update("UPDATE submission SET status=? WHERE id=?", call.<String>getArgument(1), call.<Long>getArgument(0)));
        when(submissions.selectById(50L)).thenAnswer(call -> {
            var entity = new SubmissionEntity();
            entity.setStatus(jdbc.queryForObject("SELECT status FROM submission WHERE id=50", String.class));
            return entity;
        });
        var problems = mock(ProblemMapper.class);
        var problem = new ProblemEntity();
        problem.setId(1L);
        problem.setInitSql("basic");
        problem.setAnswerSql("SELECT value FROM t");
        when(problems.selectById(1L)).thenReturn(problem);
        var cases = mock(ProblemTestcaseMapper.class);
        when(cases.selectByProblem(1L)).thenReturn(List.of(testcase(1, "basic"),
                testcase(2, "edge-one"), testcase(3, "edge-two")));
        var sandbox = mock(SandboxService.class);
        when(sandbox.execute(any())).thenReturn(new SandboxExecuteResponse("ACCEPTED", 1, "ok", true,
                List.of(), List.of(), List.of(), List.of()));
        var proxyFactory = new ProxyFactory(new JudgeResultPersistence(details, submissions));
        proxyFactory.addAdvice(new TransactionInterceptor(new DataSourceTransactionManager(source),
                new AnnotationTransactionAttributeSource()));
        var persistence = (JudgeResultPersistence) proxyFactory.getProxy();
        var judge = new JudgeService(problems, cases, sandbox, submissions, mock(ActivityRecorder.class), persistence);

        assertThrows(IllegalStateException.class, () -> judge.judge(new JudgeRequest(50L, 10L, 1L, "SELECT value FROM t")));
        assertEquals("WRONG_ANSWER", submissions.selectById(50L).getStatus());
        assertEquals(previousCases, details.load(50L, "WRONG_ANSWER"));
    }

    private ProblemTestcaseEntity testcase(int ordinal, String sql) {
        var testcase = new ProblemTestcaseEntity();
        testcase.setOrdinal(ordinal);
        testcase.setInitSql(sql);
        return testcase;
    }
}
