/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  org.springframework.http.HttpStatus
 *  org.springframework.http.HttpStatusCode
 *  org.springframework.web.bind.annotation.DeleteMapping
 *  org.springframework.web.bind.annotation.GetMapping
 *  org.springframework.web.bind.annotation.PathVariable
 *  org.springframework.web.bind.annotation.PostMapping
 *  org.springframework.web.bind.annotation.PutMapping
 *  org.springframework.web.bind.annotation.RequestBody
 *  org.springframework.web.bind.annotation.RequestParam
 *  org.springframework.web.bind.annotation.ResponseStatus
 *  org.springframework.web.bind.annotation.RestController
 *  org.springframework.web.server.ResponseStatusException
 */
package com.studentoj.problem.controller;

import com.studentoj.common.auth.AuthContext;
import com.studentoj.common.auth.RequireRole;
import com.studentoj.common.auth.Role;
import com.studentoj.problem.dto.ProblemFavoritePage;
import com.studentoj.problem.dto.ProblemResponse;
import com.studentoj.problem.dto.ProblemWindowResponse;
import com.studentoj.problem.dto.SandboxExecuteResponse;
import com.studentoj.problem.dto.SubmissionRequest;
import com.studentoj.problem.dto.SubmissionResponse;
import com.studentoj.problem.service.ProblemService;
import java.util.List;
import java.util.Map;
import org.springframework.http.HttpStatus;
import org.springframework.http.HttpStatusCode;
import org.springframework.web.bind.annotation.DeleteMapping;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.PutMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.ResponseStatus;
import org.springframework.web.bind.annotation.RestController;
import org.springframework.web.server.ResponseStatusException;

@RestController
public class ProblemController {
    private final ProblemService problemService;

    public ProblemController(ProblemService problemService) {
        this.problemService = problemService;
    }

    @GetMapping(value={"/api/problem/list"})
    public List<ProblemResponse> list() {
        return this.problemService.list(AuthContext.userId());
    }

    @GetMapping(value={"/api/problem/difficulty-counts"})
    public List<Map<String, Object>> difficultyCounts() {
        return this.problemService.difficultyCounts();
    }

    @GetMapping(value={"/api/problem/tags"})
    public List<String> tags() {
        return this.problemService.tags();
    }

    @GetMapping(value={"/api/problem/window"})
    public ProblemWindowResponse window(@RequestParam(value="centerId", required=false) Long centerId, @RequestParam(value="offset", required=false) Integer offset, @RequestParam(value="limit", defaultValue="41") int limit, @RequestParam(value="keyword", required=false) String keyword, @RequestParam(value="difficulty", required=false) String difficulty, @RequestParam(value="status", required=false) String status, @RequestParam(value="tag", required=false) String tag) {
        return this.problemService.window(AuthContext.userId(), centerId, offset, limit, keyword, difficulty, status, tag);
    }

    @GetMapping(value={"/api/problem/{id}"})
    public ProblemResponse detail(@PathVariable(value="id") Long id) {
        return this.problemService.detail(id, AuthContext.userId());
    }

    @GetMapping(value={"/api/problem/favorites"})
    @RequireRole(value={Role.STUDENT})
    public ProblemFavoritePage favorites(@RequestParam(defaultValue="0") long afterId) {
        return this.problemService.favorites(AuthContext.userId(), afterId);
    }

    @PutMapping(value={"/api/problem/{id}/favorite"})
    @ResponseStatus(value=HttpStatus.NO_CONTENT)
    @RequireRole(value={Role.STUDENT})
    public void addFavorite(@PathVariable(value="id") Long id) {
        this.problemService.addFavorite(AuthContext.userId(), id);
    }

    @DeleteMapping(value={"/api/problem/{id}/favorite"})
    @ResponseStatus(value=HttpStatus.NO_CONTENT)
    @RequireRole(value={Role.STUDENT})
    public void removeFavorite(@PathVariable(value="id") Long id) {
        this.problemService.removeFavorite(AuthContext.userId(), id);
    }

    @GetMapping(value={"/api/sql-problems/{id}"})
    public ProblemResponse sqlProblemDetail(@PathVariable(value="id") Long id) {
        return this.problemService.detail(id, AuthContext.userId());
    }

    @PostMapping(value={"/api/submission/judge"})
    @RequireRole(value={Role.STUDENT})
    public SubmissionResponse submit(@RequestBody SubmissionRequest request) {
        return this.problemService.submit(new SubmissionRequest(AuthContext.userId(), request.problemId(), request.sqlContent()));
    }

    @PostMapping(value={"/api/sql-judge/submit"})
    @RequireRole(value={Role.STUDENT})
    public SubmissionResponse sqlJudgeSubmit(@RequestBody SubmissionRequest request) {
        return this.submit(request);
    }

    @PostMapping(value={"/api/submission/run"})
    @RequireRole(value={Role.STUDENT})
    public SandboxExecuteResponse run(@RequestBody SubmissionRequest request) {
        return this.problemService.trialRun(AuthContext.userId(), request.problemId(), request.sqlContent());
    }

    @GetMapping(value={"/api/submission/list"})
    @RequireRole(value={Role.TEACHER})
    public List<SubmissionResponse> list(@RequestParam(value="groupName", required=false) String groupName, @RequestParam(value="studentId", required=false) Long studentId) {
        return this.problemService.recent(groupName, studentId);
    }

    @GetMapping(value={"/api/submission/mine"})
    @RequireRole(value={Role.STUDENT})
    public List<SubmissionResponse> mine(@RequestParam(value="problemId", required=false) Long problemId) {
        return this.problemService.mine(AuthContext.userId(), problemId);
    }

    @GetMapping(value={"/api/sql-judge/history"})
    @RequireRole(value={Role.STUDENT})
    public List<SubmissionResponse> sqlJudgeHistory(@RequestParam(value="problemId", required=false) Long problemId) {
        return this.problemService.mine(AuthContext.userId(), problemId);
    }

    @GetMapping(value={"/api/submission/{id}"})
    @RequireRole(value={Role.STUDENT, Role.TEACHER})
    public SubmissionResponse one(@PathVariable(value="id") Long id) {
        SubmissionResponse submission = this.problemService.getSubmission(id);
        if (!AuthContext.isTeacher() && !AuthContext.userId().equals(submission.userId())) {
            throw new ResponseStatusException((HttpStatusCode)HttpStatus.FORBIDDEN, "No permission to access this submission");
        }
        return submission;
    }

    @GetMapping(value={"/api/sql-judge/history/{id}"})
    @RequireRole(value={Role.STUDENT, Role.TEACHER})
    public SubmissionResponse sqlJudgeHistoryOne(@PathVariable(value="id") Long id) {
        return this.one(id);
    }
}

