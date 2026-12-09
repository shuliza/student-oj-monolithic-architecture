/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.fasterxml.jackson.databind.JsonNode
 *  com.fasterxml.jackson.databind.ObjectMapper
 *  lombok.Generated
 *  org.slf4j.Logger
 *  org.slf4j.LoggerFactory
 *  org.springframework.http.MediaType
 *  org.springframework.retry.annotation.Backoff
 *  org.springframework.retry.annotation.Retryable
 *  org.springframework.stereotype.Component
 *  org.springframework.util.StringUtils
 *  org.springframework.web.client.RestClient
 *  org.springframework.web.client.RestClient$RequestBodySpec
 */
package com.studentoj.leetcodecrawler.client;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.studentoj.leetcodecrawler.client.LeetCodeClient;
import com.studentoj.leetcodecrawler.config.LeetCodeCrawlerProperties;
import com.studentoj.leetcodecrawler.dto.LeetCodeProblemDetail;
import com.studentoj.leetcodecrawler.dto.LeetCodeProblemSummary;
import java.nio.charset.Charset;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.concurrent.ThreadLocalRandom;
import lombok.Generated;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.http.MediaType;
import org.springframework.retry.annotation.Backoff;
import org.springframework.retry.annotation.Retryable;
import org.springframework.stereotype.Component;
import org.springframework.util.StringUtils;
import org.springframework.web.client.RestClient;

@Component
public class LeetCodeGraphQLClient
implements LeetCodeClient {
    @Generated
    private static final Logger log = LoggerFactory.getLogger(LeetCodeGraphQLClient.class);
    private static final String PROBLEM_LIST_QUERY = "query problemsetQuestionList($categorySlug: String, $limit: Int, $skip: Int, $filters: QuestionFilterInput) {\n  problemsetQuestionListV2(categorySlug: $categorySlug, limit: $limit, skip: $skip, filters: $filters) {\n    totalLength\n    hasMore\n    questions {\n      title\n      translatedTitle\n      titleSlug\n      difficulty\n      paidOnly\n      topicTags { name slug }\n    }\n  }\n}\n";
    private static final String PROBLEM_DETAIL_QUERY = "query questionData($titleSlug: String!) {\n  question(titleSlug: $titleSlug) {\n    questionId\n    title\n    translatedTitle\n    titleSlug\n    content\n    translatedContent\n    difficulty\n    hints\n    mysqlSchemas\n    topicTags { name slug }\n    codeSnippets { lang langSlug code }\n  }\n}\n";
    private final RestClient leetCodeRestClient;
    private final ObjectMapper objectMapper;
    private final LeetCodeCrawlerProperties properties;

    @Override
    @Retryable(retryFor={RuntimeException.class}, maxAttempts=3, backoff=@Backoff(delay=1000L, multiplier=2.0))
    public List<LeetCodeProblemSummary> fetchDatabaseProblems() {
        ArrayList<LeetCodeProblemSummary> results = new ArrayList<LeetCodeProblemSummary>();
        int total = Integer.MAX_VALUE;
        for (int skip = 0; skip < total; skip += this.properties.pageSize()) {
            JsonNode root = this.execute(PROBLEM_LIST_QUERY, Map.of("categorySlug", this.properties.categorySlug(), "limit", this.properties.pageSize(), "skip", skip, "filters", Map.of("filterCombineType", "ALL", "topicFilter", Map.of("topicSlugs", List.of("database"), "operator", "IS"))));
            JsonNode listNode = root.path("data").path("problemsetQuestionListV2");
            total = listNode.path("totalLength").asInt(0);
            JsonNode questions = listNode.path("questions");
            for (JsonNode question : questions) {
                List<String> tags = this.readTags(question.path("topicTags"));
                LeetCodeProblemSummary summary = new LeetCodeProblemSummary(this.firstText(question.path("translatedTitle"), question.path("title")), question.path("titleSlug").asText(), question.path("difficulty").asText(), tags, question.path("paidOnly").asBoolean(false));
                if (summary.paidOnly() || !summary.isSqlProblem()) continue;
                results.add(summary);
            }
            this.randomDelay();
        }
        return results;
    }

    @Override
    @Retryable(retryFor={RuntimeException.class}, maxAttempts=3, backoff=@Backoff(delay=1000L, multiplier=2.0))
    public LeetCodeProblemDetail fetchProblemDetail(String titleSlug) {
        JsonNode question = this.execute(PROBLEM_DETAIL_QUERY, Map.of("titleSlug", titleSlug)).path("data").path("question");
        if (question.isMissingNode() || question.isNull()) {
            throw new IllegalStateException("LeetCode question not found: " + titleSlug);
        }
        ArrayList<LeetCodeProblemDetail.CodeSnippet> snippets = new ArrayList<LeetCodeProblemDetail.CodeSnippet>();
        for (JsonNode snippet : question.path("codeSnippets")) {
            snippets.add(new LeetCodeProblemDetail.CodeSnippet(snippet.path("lang").asText(), snippet.path("langSlug").asText(), snippet.path("code").asText()));
        }
        ArrayList<String> hints = new ArrayList<String>();
        for (JsonNode hint : question.path("hints")) {
            hints.add(hint.asText());
        }
        this.randomDelay();
        return new LeetCodeProblemDetail(this.firstText(question.path("translatedTitle"), question.path("title")), question.path("titleSlug").asText(), question.path("difficulty").asText(), this.firstText(question.path("translatedContent"), question.path("content")), this.readTags(question.path("topicTags")), hints, snippets, this.readMysqlSchemas(question.path("mysqlSchemas")));
    }

    JsonNode execute(String query, Map<String, Object> variables) {
        HashMap<String, Object> body = new HashMap<String, Object>();
        body.put("query", query);
        body.put("variables", variables);
        byte[] payloadBytes = (byte[])((RestClient.RequestBodySpec)((RestClient.RequestBodySpec)((RestClient.RequestBodySpec)this.leetCodeRestClient.post().contentType(MediaType.APPLICATION_JSON).accept(new MediaType[]{MediaType.APPLICATION_JSON})).acceptCharset(new Charset[]{StandardCharsets.UTF_8})).headers(headers -> {
            if (StringUtils.hasText((String)this.properties.cookie())) {
                headers.add("Cookie", this.properties.cookie());
            }
        })).body(body).exchange((request, response) -> {
            if (response.getStatusCode().isError()) {
                throw new IllegalStateException("LeetCode GraphQL HTTP error: " + String.valueOf(response.getStatusCode()));
            }
            return response.getBody().readAllBytes();
        });
        String payload = new String(payloadBytes == null ? new byte[]{} : payloadBytes, StandardCharsets.UTF_8);
        try {
            JsonNode root = this.objectMapper.readTree(payload);
            JsonNode errors = root.path("errors");
            if (errors.isArray() && !errors.isEmpty()) {
                throw new IllegalStateException("LeetCode GraphQL errors: " + String.valueOf(errors));
            }
            return root;
        }
        catch (Exception ex) {
            throw new IllegalStateException("Failed to parse LeetCode GraphQL response", ex);
        }
    }

    private List<String> readTags(JsonNode nodes) {
        ArrayList<String> tags = new ArrayList<String>();
        for (JsonNode node : nodes) {
            String name = node.path("name").asText();
            if ("Database".equalsIgnoreCase(name)) {
                name = "\u6570\u636e\u5e93";
            }
            if (!StringUtils.hasText((String)name)) continue;
            tags.add(name);
        }
        return tags;
    }

    private String readMysqlSchemas(JsonNode node) {
        if (node == null || node.isMissingNode() || node.isNull()) {
            return "";
        }
        if (node.isArray()) {
            ArrayList<String> statements = new ArrayList<String>();
            for (JsonNode item : node) {
                String value = item.asText("");
                if (!StringUtils.hasText((String)value)) continue;
                statements.add(value.trim());
            }
            return String.join((CharSequence)";\n", statements);
        }
        return node.asText("");
    }

    private String firstText(JsonNode preferred, JsonNode fallback) {
        String preferredText;
        String string = preferredText = preferred == null ? "" : preferred.asText("");
        if (StringUtils.hasText((String)preferredText)) {
            return preferredText;
        }
        return fallback == null ? "" : fallback.asText("");
    }

    private void randomDelay() {
        long min = Math.max(0L, this.properties.requestMinDelayMs());
        long max = Math.max(min, this.properties.requestMaxDelayMs());
        long sleepMillis = ThreadLocalRandom.current().nextLong(min, max + 1L);
        try {
            Thread.sleep(sleepMillis);
        }
        catch (InterruptedException ex) {
            Thread.currentThread().interrupt();
            throw new IllegalStateException("Crawler request delay interrupted", ex);
        }
    }

    @Generated
    public LeetCodeGraphQLClient(RestClient leetCodeRestClient, ObjectMapper objectMapper, LeetCodeCrawlerProperties properties) {
        this.leetCodeRestClient = leetCodeRestClient;
        this.objectMapper = objectMapper;
        this.properties = properties;
    }
}

