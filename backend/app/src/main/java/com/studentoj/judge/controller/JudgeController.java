/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  org.springframework.web.bind.annotation.GetMapping
 *  org.springframework.web.bind.annotation.PathVariable
 *  org.springframework.web.bind.annotation.PostMapping
 *  org.springframework.web.bind.annotation.RequestBody
 *  org.springframework.web.bind.annotation.RequestMapping
 *  org.springframework.web.bind.annotation.RestController
 */
package com.studentoj.judge.controller;

import com.studentoj.common.auth.RequireRole;
import com.studentoj.common.auth.Role;
import com.studentoj.judge.dto.JudgeRequest;
import com.studentoj.judge.dto.JudgeResult;
import com.studentoj.judge.service.JudgeService;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

@RestController
@RequestMapping(value={"/api/judge"})
public class JudgeController {
    private final JudgeService judgeService;

    public JudgeController(JudgeService judgeService) {
        this.judgeService = judgeService;
    }

    @PostMapping(value={"/run"})
    @RequireRole(value={Role.TEACHER})
    public JudgeResult judge(@RequestBody JudgeRequest request) {
        return this.judgeService.judge(request);
    }

    @PostMapping(value={"/rejudge/{submissionId}"})
    @RequireRole(value={Role.TEACHER})
    public JudgeResult rejudge(@PathVariable(value="submissionId") Long submissionId) {
        return this.judgeService.rejudge(submissionId);
    }

    @GetMapping(value={"/health"})
    public String health() {
        return "judge ok";
    }
}

