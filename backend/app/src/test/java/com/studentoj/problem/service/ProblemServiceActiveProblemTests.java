package com.studentoj.problem.service;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.verifyNoInteractions;
import static org.mockito.Mockito.when;

import com.studentoj.judge.service.JudgeDetailStore;
import com.studentoj.judge.service.JudgeService;
import com.studentoj.problem.dto.SubmissionRequest;
import com.studentoj.problem.mapper.ProblemMapper;
import com.studentoj.problem.mapper.SubmissionMapper;
import com.studentoj.sandbox.service.SandboxService;
import org.junit.jupiter.api.Test;
import org.springframework.web.server.ResponseStatusException;

class ProblemServiceActiveProblemTests {
    @Test
    void studentsCannotReadSubmitOrRunInactiveProblemsById() {
        ProblemMapper problems = mock(ProblemMapper.class);
        SubmissionMapper submissions = mock(SubmissionMapper.class);
        JudgeService judge = mock(JudgeService.class);
        SandboxService sandbox = mock(SandboxService.class);
        ProblemService service = new ProblemService(problems, submissions, judge, sandbox,
                new RunRateLimiter(), mock(JudgeDetailStore.class));
        when(problems.selectPublicById(88L)).thenReturn(null);
        when(problems.selectActiveById(88L)).thenReturn(null);

        var detailError = assertThrows(ResponseStatusException.class, () -> service.detail(88L, 17L));
        var submitError = assertThrows(ResponseStatusException.class,
                () -> service.submit(new SubmissionRequest(17L, 88L, "SELECT 1")));
        var runError = assertThrows(ResponseStatusException.class,
                () -> service.trialRun(17L, 88L, "SELECT 1"));

        assertEquals(404, detailError.getStatusCode().value());
        assertEquals(404, submitError.getStatusCode().value());
        assertEquals(404, runError.getStatusCode().value());
        verify(problems).selectPublicById(88L);
        verify(problems, org.mockito.Mockito.times(2)).selectActiveById(88L);
        verifyNoInteractions(submissions, judge, sandbox);
    }
}
