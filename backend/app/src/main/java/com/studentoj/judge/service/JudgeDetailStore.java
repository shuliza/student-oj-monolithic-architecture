/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.fasterxml.jackson.core.JsonProcessingException
 *  com.fasterxml.jackson.core.type.TypeReference
 *  com.fasterxml.jackson.databind.ObjectMapper
 *  org.springframework.context.annotation.DependsOn
 *  org.springframework.stereotype.Service
 */
package com.studentoj.judge.service;

import com.fasterxml.jackson.core.JsonProcessingException;
import com.fasterxml.jackson.core.type.TypeReference;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.studentoj.judge.dto.TestcaseResult;
import com.studentoj.judge.mapper.JudgeDetailMapper;
import java.util.List;
import org.springframework.context.annotation.DependsOn;
import org.springframework.stereotype.Service;

@Service
@DependsOn(value={"judgeDetailSchemaMigration"})
public class JudgeDetailStore {
    private final JudgeDetailMapper mapper;
    private final ObjectMapper json;

    public JudgeDetailStore(JudgeDetailMapper mapper, ObjectMapper json) {
        this.mapper = mapper;
        this.json = json;
    }

    public void save(Long submissionId, List<TestcaseResult> cases) {
        if (cases == null || cases.isEmpty()) {
            this.mapper.delete(submissionId);
            return;
        }
        try {
            this.mapper.save(submissionId, this.json.writeValueAsString(cases));
        }
        catch (JsonProcessingException e) {
            throw new IllegalStateException("\u65e0\u6cd5\u4fdd\u5b58\u6d4b\u8bd5\u96c6\u7ed3\u679c", e);
        }
    }

    public List<TestcaseResult> load(Long submissionId, String status) {
        if ("ACCEPTED".equals(status)) {
            return List.of();
        }
        String payload = this.mapper.select(submissionId);
        if (payload == null || payload.isBlank()) {
            return List.of();
        }
        try {
            return (List)this.json.readValue(payload, (TypeReference)new TypeReference<List<TestcaseResult>>(){});
        }
        catch (JsonProcessingException e) {
            throw new IllegalStateException("\u65e0\u6cd5\u8bfb\u53d6\u6d4b\u8bd5\u96c6\u7ed3\u679c", e);
        }
    }
}

