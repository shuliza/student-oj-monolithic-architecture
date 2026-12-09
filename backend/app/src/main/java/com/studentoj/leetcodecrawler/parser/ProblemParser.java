/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  lombok.Generated
 *  org.springframework.stereotype.Component
 */
package com.studentoj.leetcodecrawler.parser;

import com.studentoj.leetcodecrawler.dto.LeetCodeProblemDetail;
import com.studentoj.leetcodecrawler.dto.ParsedProblem;
import com.studentoj.leetcodecrawler.generator.TestCaseGenerator;
import com.studentoj.leetcodecrawler.parser.ExampleParser;
import com.studentoj.leetcodecrawler.parser.HtmlContentParser;
import com.studentoj.leetcodecrawler.parser.SchemaParser;
import lombok.Generated;
import org.springframework.stereotype.Component;

@Component
public class ProblemParser {
    private final HtmlContentParser htmlContentParser;
    private final ExampleParser exampleParser;
    private final SchemaParser schemaParser;
    private final TestCaseGenerator testCaseGenerator;

    public ParsedProblem parse(LeetCodeProblemDetail detail) {
        String contentText = this.htmlContentParser.toPlainText(detail.content());
        String example = this.exampleParser.extractExamples(detail.content());
        String expectedOutput = this.exampleParser.extractExpectedOutput(example);
        SchemaParser.SchemaParseResult schema = this.schemaParser.parse(detail.content(), detail.mysqlSchemas(), example);
        String tags = String.join((CharSequence)",", detail.tags());
        String testCases = this.testCaseGenerator.generate(schema.schemaInfo(), schema.sampleData(), expectedOutput, contentText, tags);
        return new ParsedProblem(contentText, example, schema.schemaInfo(), schema.sampleData(), expectedOutput, testCases);
    }

    @Generated
    public ProblemParser(HtmlContentParser htmlContentParser, ExampleParser exampleParser, SchemaParser schemaParser, TestCaseGenerator testCaseGenerator) {
        this.htmlContentParser = htmlContentParser;
        this.exampleParser = exampleParser;
        this.schemaParser = schemaParser;
        this.testCaseGenerator = testCaseGenerator;
    }
}

