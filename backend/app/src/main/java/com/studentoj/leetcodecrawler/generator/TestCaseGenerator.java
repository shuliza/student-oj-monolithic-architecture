/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.fasterxml.jackson.core.JsonProcessingException
 *  com.fasterxml.jackson.databind.ObjectMapper
 *  lombok.Generated
 *  org.springframework.stereotype.Component
 *  org.springframework.util.StringUtils
 */
package com.studentoj.leetcodecrawler.generator;

import com.fasterxml.jackson.core.JsonProcessingException;
import com.fasterxml.jackson.databind.ObjectMapper;
import java.util.ArrayList;
import java.util.Locale;
import java.util.Map;
import lombok.Generated;
import org.springframework.stereotype.Component;
import org.springframework.util.StringUtils;

@Component
public class TestCaseGenerator {
    private final ObjectMapper objectMapper;

    public String generate(String schemaInfo, String sampleData, String expectedOutput, String contentText, String tags) {
        ArrayList<Map<String, String>> cases = new ArrayList<Map<String, String>>();
        String baseInput = this.joinSql(schemaInfo, sampleData);
        cases.add(Map.of("input", baseInput, "output", this.nullToEmpty(expectedOutput)));
        String typeHints = (contentText + " " + tags).toUpperCase(Locale.ROOT);
        if (typeHints.contains("JOIN")) {
            cases.add(Map.of("input", baseInput + System.lineSeparator() + "-- JOIN edge case: unmatched rows should be handled by the submitted SQL.", "output", ""));
        }
        if (typeHints.contains("GROUP") || typeHints.contains("HAVING")) {
            cases.add(Map.of("input", baseInput + System.lineSeparator() + "-- GROUP BY edge case: duplicate groups and empty groups should be considered.", "output", ""));
        }
        if (typeHints.contains("ORDER")) {
            cases.add(Map.of("input", baseInput + System.lineSeparator() + "-- ORDER BY edge case: tied values should follow the problem statement.", "output", ""));
        }
        if (typeHints.contains("UNION")) {
            cases.add(Map.of("input", baseInput + System.lineSeparator() + "-- UNION edge case: duplicate rows should be considered.", "output", ""));
        }
        if (typeHints.contains("WINDOW") || typeHints.contains("RANK") || typeHints.contains("OVER")) {
            cases.add(Map.of("input", baseInput + System.lineSeparator() + "-- WINDOW edge case: partition ties should be considered.", "output", ""));
        }
        if (typeHints.contains("WITH") || typeHints.contains("CTE")) {
            cases.add(Map.of("input", baseInput + System.lineSeparator() + "-- CTE edge case: recursive or multi-step derivation should be considered.", "output", ""));
        }
        try {
            return this.objectMapper.writerWithDefaultPrettyPrinter().writeValueAsString(cases);
        }
        catch (JsonProcessingException ex) {
            throw new IllegalStateException("Failed to generate test case JSON", ex);
        }
    }

    private String joinSql(String schemaInfo, String sampleData) {
        StringBuilder builder = new StringBuilder();
        if (StringUtils.hasText((String)schemaInfo)) {
            builder.append(schemaInfo.trim());
        }
        if (StringUtils.hasText((String)sampleData)) {
            if (!builder.isEmpty()) {
                builder.append(System.lineSeparator());
            }
            builder.append(sampleData.trim());
        }
        return builder.toString();
    }

    private String nullToEmpty(String value) {
        return value == null ? "" : value;
    }

    @Generated
    public TestCaseGenerator(ObjectMapper objectMapper) {
        this.objectMapper = objectMapper;
    }
}

