/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.baomidou.mybatisplus.annotation.IdType
 *  com.baomidou.mybatisplus.annotation.TableId
 *  com.baomidou.mybatisplus.annotation.TableName
 *  lombok.Generated
 */
package com.studentoj.leetcodecrawler.entity;

import com.baomidou.mybatisplus.annotation.IdType;
import com.baomidou.mybatisplus.annotation.TableId;
import com.baomidou.mybatisplus.annotation.TableName;
import java.time.LocalDateTime;
import lombok.Generated;

@TableName(value="sql_problem")
public class SqlProblem {
    @TableId(type=IdType.AUTO)
    private Long id;
    private String title;
    private String titleSlug;
    private String difficulty;
    private String content;
    private String contentText;
    private String example;
    private String schemaInfo;
    private String sampleData;
    private String expectedOutput;
    private String testCases;
    private String hint;
    private String tags;
    private String source;
    private String sourceUrl;
    private LocalDateTime createTime;
    private LocalDateTime updateTime;

    @Generated
    public SqlProblem() {
    }

    @Generated
    public Long getId() {
        return this.id;
    }

    @Generated
    public String getTitle() {
        return this.title;
    }

    @Generated
    public String getTitleSlug() {
        return this.titleSlug;
    }

    @Generated
    public String getDifficulty() {
        return this.difficulty;
    }

    @Generated
    public String getContent() {
        return this.content;
    }

    @Generated
    public String getContentText() {
        return this.contentText;
    }

    @Generated
    public String getExample() {
        return this.example;
    }

    @Generated
    public String getSchemaInfo() {
        return this.schemaInfo;
    }

    @Generated
    public String getSampleData() {
        return this.sampleData;
    }

    @Generated
    public String getExpectedOutput() {
        return this.expectedOutput;
    }

    @Generated
    public String getTestCases() {
        return this.testCases;
    }

    @Generated
    public String getHint() {
        return this.hint;
    }

    @Generated
    public String getTags() {
        return this.tags;
    }

    @Generated
    public String getSource() {
        return this.source;
    }

    @Generated
    public String getSourceUrl() {
        return this.sourceUrl;
    }

    @Generated
    public LocalDateTime getCreateTime() {
        return this.createTime;
    }

    @Generated
    public LocalDateTime getUpdateTime() {
        return this.updateTime;
    }

    @Generated
    public void setId(Long id) {
        this.id = id;
    }

    @Generated
    public void setTitle(String title) {
        this.title = title;
    }

    @Generated
    public void setTitleSlug(String titleSlug) {
        this.titleSlug = titleSlug;
    }

    @Generated
    public void setDifficulty(String difficulty) {
        this.difficulty = difficulty;
    }

    @Generated
    public void setContent(String content) {
        this.content = content;
    }

    @Generated
    public void setContentText(String contentText) {
        this.contentText = contentText;
    }

    @Generated
    public void setExample(String example) {
        this.example = example;
    }

    @Generated
    public void setSchemaInfo(String schemaInfo) {
        this.schemaInfo = schemaInfo;
    }

    @Generated
    public void setSampleData(String sampleData) {
        this.sampleData = sampleData;
    }

    @Generated
    public void setExpectedOutput(String expectedOutput) {
        this.expectedOutput = expectedOutput;
    }

    @Generated
    public void setTestCases(String testCases) {
        this.testCases = testCases;
    }

    @Generated
    public void setHint(String hint) {
        this.hint = hint;
    }

    @Generated
    public void setTags(String tags) {
        this.tags = tags;
    }

    @Generated
    public void setSource(String source) {
        this.source = source;
    }

    @Generated
    public void setSourceUrl(String sourceUrl) {
        this.sourceUrl = sourceUrl;
    }

    @Generated
    public void setCreateTime(LocalDateTime createTime) {
        this.createTime = createTime;
    }

    @Generated
    public void setUpdateTime(LocalDateTime updateTime) {
        this.updateTime = updateTime;
    }

    @Generated
    public boolean equals(Object o) {
        if (o == this) {
            return true;
        }
        if (!(o instanceof SqlProblem)) {
            return false;
        }
        SqlProblem other = (SqlProblem)o;
        if (!other.canEqual(this)) {
            return false;
        }
        Long this$id = this.getId();
        Long other$id = other.getId();
        if (this$id == null ? other$id != null : !((Object)this$id).equals(other$id)) {
            return false;
        }
        String this$title = this.getTitle();
        String other$title = other.getTitle();
        if (this$title == null ? other$title != null : !this$title.equals(other$title)) {
            return false;
        }
        String this$titleSlug = this.getTitleSlug();
        String other$titleSlug = other.getTitleSlug();
        if (this$titleSlug == null ? other$titleSlug != null : !this$titleSlug.equals(other$titleSlug)) {
            return false;
        }
        String this$difficulty = this.getDifficulty();
        String other$difficulty = other.getDifficulty();
        if (this$difficulty == null ? other$difficulty != null : !this$difficulty.equals(other$difficulty)) {
            return false;
        }
        String this$content = this.getContent();
        String other$content = other.getContent();
        if (this$content == null ? other$content != null : !this$content.equals(other$content)) {
            return false;
        }
        String this$contentText = this.getContentText();
        String other$contentText = other.getContentText();
        if (this$contentText == null ? other$contentText != null : !this$contentText.equals(other$contentText)) {
            return false;
        }
        String this$example = this.getExample();
        String other$example = other.getExample();
        if (this$example == null ? other$example != null : !this$example.equals(other$example)) {
            return false;
        }
        String this$schemaInfo = this.getSchemaInfo();
        String other$schemaInfo = other.getSchemaInfo();
        if (this$schemaInfo == null ? other$schemaInfo != null : !this$schemaInfo.equals(other$schemaInfo)) {
            return false;
        }
        String this$sampleData = this.getSampleData();
        String other$sampleData = other.getSampleData();
        if (this$sampleData == null ? other$sampleData != null : !this$sampleData.equals(other$sampleData)) {
            return false;
        }
        String this$expectedOutput = this.getExpectedOutput();
        String other$expectedOutput = other.getExpectedOutput();
        if (this$expectedOutput == null ? other$expectedOutput != null : !this$expectedOutput.equals(other$expectedOutput)) {
            return false;
        }
        String this$testCases = this.getTestCases();
        String other$testCases = other.getTestCases();
        if (this$testCases == null ? other$testCases != null : !this$testCases.equals(other$testCases)) {
            return false;
        }
        String this$hint = this.getHint();
        String other$hint = other.getHint();
        if (this$hint == null ? other$hint != null : !this$hint.equals(other$hint)) {
            return false;
        }
        String this$tags = this.getTags();
        String other$tags = other.getTags();
        if (this$tags == null ? other$tags != null : !this$tags.equals(other$tags)) {
            return false;
        }
        String this$source = this.getSource();
        String other$source = other.getSource();
        if (this$source == null ? other$source != null : !this$source.equals(other$source)) {
            return false;
        }
        String this$sourceUrl = this.getSourceUrl();
        String other$sourceUrl = other.getSourceUrl();
        if (this$sourceUrl == null ? other$sourceUrl != null : !this$sourceUrl.equals(other$sourceUrl)) {
            return false;
        }
        LocalDateTime this$createTime = this.getCreateTime();
        LocalDateTime other$createTime = other.getCreateTime();
        if (this$createTime == null ? other$createTime != null : !((Object)this$createTime).equals(other$createTime)) {
            return false;
        }
        LocalDateTime this$updateTime = this.getUpdateTime();
        LocalDateTime other$updateTime = other.getUpdateTime();
        return !(this$updateTime == null ? other$updateTime != null : !((Object)this$updateTime).equals(other$updateTime));
    }

    @Generated
    protected boolean canEqual(Object other) {
        return other instanceof SqlProblem;
    }

    @Generated
    public int hashCode() {
        int PRIME = 59;
        int result = 1;
        Long $id = this.getId();
        result = result * 59 + ($id == null ? 43 : ((Object)$id).hashCode());
        String $title = this.getTitle();
        result = result * 59 + ($title == null ? 43 : $title.hashCode());
        String $titleSlug = this.getTitleSlug();
        result = result * 59 + ($titleSlug == null ? 43 : $titleSlug.hashCode());
        String $difficulty = this.getDifficulty();
        result = result * 59 + ($difficulty == null ? 43 : $difficulty.hashCode());
        String $content = this.getContent();
        result = result * 59 + ($content == null ? 43 : $content.hashCode());
        String $contentText = this.getContentText();
        result = result * 59 + ($contentText == null ? 43 : $contentText.hashCode());
        String $example = this.getExample();
        result = result * 59 + ($example == null ? 43 : $example.hashCode());
        String $schemaInfo = this.getSchemaInfo();
        result = result * 59 + ($schemaInfo == null ? 43 : $schemaInfo.hashCode());
        String $sampleData = this.getSampleData();
        result = result * 59 + ($sampleData == null ? 43 : $sampleData.hashCode());
        String $expectedOutput = this.getExpectedOutput();
        result = result * 59 + ($expectedOutput == null ? 43 : $expectedOutput.hashCode());
        String $testCases = this.getTestCases();
        result = result * 59 + ($testCases == null ? 43 : $testCases.hashCode());
        String $hint = this.getHint();
        result = result * 59 + ($hint == null ? 43 : $hint.hashCode());
        String $tags = this.getTags();
        result = result * 59 + ($tags == null ? 43 : $tags.hashCode());
        String $source = this.getSource();
        result = result * 59 + ($source == null ? 43 : $source.hashCode());
        String $sourceUrl = this.getSourceUrl();
        result = result * 59 + ($sourceUrl == null ? 43 : $sourceUrl.hashCode());
        LocalDateTime $createTime = this.getCreateTime();
        result = result * 59 + ($createTime == null ? 43 : ((Object)$createTime).hashCode());
        LocalDateTime $updateTime = this.getUpdateTime();
        result = result * 59 + ($updateTime == null ? 43 : ((Object)$updateTime).hashCode());
        return result;
    }

    @Generated
    public String toString() {
        return "SqlProblem(id=" + this.getId() + ", title=" + this.getTitle() + ", titleSlug=" + this.getTitleSlug() + ", difficulty=" + this.getDifficulty() + ", content=" + this.getContent() + ", contentText=" + this.getContentText() + ", example=" + this.getExample() + ", schemaInfo=" + this.getSchemaInfo() + ", sampleData=" + this.getSampleData() + ", expectedOutput=" + this.getExpectedOutput() + ", testCases=" + this.getTestCases() + ", hint=" + this.getHint() + ", tags=" + this.getTags() + ", source=" + this.getSource() + ", sourceUrl=" + this.getSourceUrl() + ", createTime=" + String.valueOf(this.getCreateTime()) + ", updateTime=" + String.valueOf(this.getUpdateTime()) + ")";
    }
}

