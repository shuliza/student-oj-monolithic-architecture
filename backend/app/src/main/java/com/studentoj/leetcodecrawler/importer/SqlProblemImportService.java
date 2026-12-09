/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  lombok.Generated
 *  org.slf4j.Logger
 *  org.slf4j.LoggerFactory
 *  org.springframework.stereotype.Service
 */
package com.studentoj.leetcodecrawler.importer;

import com.studentoj.leetcodecrawler.client.LeetCodeClient;
import com.studentoj.leetcodecrawler.config.LeetCodeCrawlerProperties;
import com.studentoj.leetcodecrawler.dto.LeetCodeProblemDetail;
import com.studentoj.leetcodecrawler.dto.LeetCodeProblemSummary;
import com.studentoj.leetcodecrawler.dto.ParsedProblem;
import com.studentoj.leetcodecrawler.entity.SqlProblem;
import com.studentoj.leetcodecrawler.importer.ProblemImporter;
import com.studentoj.leetcodecrawler.parser.ProblemParser;
import java.util.List;
import java.util.Locale;
import java.util.regex.Pattern;
import lombok.Generated;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.stereotype.Service;

@Service
public class SqlProblemImportService {
    @Generated
    private static final Logger log = LoggerFactory.getLogger(SqlProblemImportService.class);
    private static final Pattern DML_PROMPT = Pattern.compile("(?i)(delete\\s*(?:\u8bed\u53e5|statement)|update\\s*(?:\u8bed\u53e5|statement)|insert\\s*(?:\u8bed\u53e5|statement)|\u76f4\u63a5\u4fee\u6539|\u4e0d\u80fd\u4f7f\u7528\\s*select|\u5220\u9664\\s*\u6240\u6709\u91cd\u590d|\u4ea4\u6362\\s*\u6240\u6709)");
    private final LeetCodeClient leetCodeClient;
    private final ProblemParser problemParser;
    private final ProblemImporter problemImporter;
    private final LeetCodeCrawlerProperties properties;

    public SyncResult syncAll() {
        log.info("\u5f00\u59cb\u540c\u6b65 LeetCode Database SQL \u9898\u76ee");
        List<LeetCodeProblemSummary> summaries = this.leetCodeClient.fetchDatabaseProblems();
        log.info("\u53d1\u73b0\u9898\u76ee\u6570\u91cf: {}", (Object)summaries.size());
        int inserted = 0;
        int updated = 0;
        int skipped = 0;
        int failed = 0;
        for (LeetCodeProblemSummary summary : summaries) {
            log.info("\u53d1\u73b0\u9898\u76ee: {}", (Object)summary.title());
            if (this.isNonQueryPrompt(summary.title())) {
                ++skipped;
                log.info("\u8df3\u8fc7\u975e\u67e5\u8be2\u9898\u76ee: {}", (Object)summary.title());
                continue;
            }
            try {
                String content;
                LeetCodeProblemDetail detail = this.leetCodeClient.fetchProblemDetail(summary.titleSlug());
                String string = content = detail.content() == null ? "" : detail.content();
                if (this.isNonQueryPrompt(detail.title()) || DML_PROMPT.matcher(content).find()) {
                    ++skipped;
                    log.info("\u8df3\u8fc7\u975e\u67e5\u8be2\u9898\u76ee: {}", (Object)detail.title());
                    continue;
                }
                ParsedProblem parsed = this.problemParser.parse(detail);
                log.info("\u89e3\u6790\u6210\u529f: {}", (Object)detail.title());
                ProblemImporter.ImportResult result = this.problemImporter.upsert(this.toEntity(detail, parsed));
                if (result == ProblemImporter.ImportResult.INSERTED) {
                    ++inserted;
                    continue;
                }
                if (result == ProblemImporter.ImportResult.UPDATED) {
                    ++updated;
                    continue;
                }
                ++skipped;
            }
            catch (Exception ex) {
                ++failed;
                log.error("\u5931\u8d25\u539f\u56e0: {} - {}", new Object[]{summary.titleSlug(), ex.getMessage(), ex});
            }
        }
        log.info("\u540c\u6b65\u7ed3\u675f: inserted={}, updated={}, skipped={}, failed={}", new Object[]{inserted, updated, skipped, failed});
        return new SyncResult(summaries.size(), inserted, updated, skipped, failed);
    }

    private boolean isNonQueryPrompt(String title) {
        String text = title == null ? "" : title.toLowerCase(Locale.ROOT);
        return text.contains("\u5220\u9664\u91cd\u590d\u7684\u7535\u5b50\u90ae\u7bb1") || text.contains("\u53d8\u66f4\u6027\u522b");
    }

    public SyncResult syncIncremental() {
        log.info("\u5f00\u59cb\u589e\u91cf\u540c\u6b65 LeetCode Database SQL \u9898\u76ee\uff0c\u516c\u5f00 GraphQL \u672a\u7a33\u5b9a\u66b4\u9732\u9898\u76ee\u66f4\u65b0\u65f6\u95f4\uff0c\u4f7f\u7528 titleSlug \u552f\u4e00\u952e\u548c\u5185\u5bb9\u5dee\u5f02\u8df3\u8fc7\u672a\u53d8\u5316\u9898\u76ee");
        return this.syncAll();
    }

    private SqlProblem toEntity(LeetCodeProblemDetail detail, ParsedProblem parsed) {
        SqlProblem problem = new SqlProblem();
        problem.setTitle(detail.title());
        problem.setTitleSlug(detail.titleSlug());
        problem.setDifficulty(detail.difficulty());
        problem.setContent(detail.content());
        problem.setContentText(parsed.contentText());
        problem.setExample(parsed.example());
        problem.setSchemaInfo(parsed.schemaInfo());
        problem.setSampleData(parsed.sampleData());
        problem.setExpectedOutput(parsed.expectedOutput());
        problem.setTestCases(parsed.testCases());
        problem.setHint(String.join((CharSequence)System.lineSeparator(), detail.hints()));
        problem.setTags(String.join((CharSequence)",", detail.tags()));
        problem.setSource("LeetCode");
        problem.setSourceUrl(this.properties.baseUrl() + "/problems/" + detail.titleSlug() + "/");
        return problem;
    }

    @Generated
    public SqlProblemImportService(LeetCodeClient leetCodeClient, ProblemParser problemParser, ProblemImporter problemImporter, LeetCodeCrawlerProperties properties) {
        this.leetCodeClient = leetCodeClient;
        this.problemParser = problemParser;
        this.problemImporter = problemImporter;
        this.properties = properties;
    }

    public record SyncResult(int discovered, int inserted, int updated, int skipped, int failed) {
    }
}

