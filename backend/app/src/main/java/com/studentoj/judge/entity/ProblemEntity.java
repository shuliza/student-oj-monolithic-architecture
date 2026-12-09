/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.baomidou.mybatisplus.annotation.IdType
 *  com.baomidou.mybatisplus.annotation.TableId
 *  com.baomidou.mybatisplus.annotation.TableName
 */
package com.studentoj.judge.entity;

import com.baomidou.mybatisplus.annotation.IdType;
import com.baomidou.mybatisplus.annotation.TableId;
import com.baomidou.mybatisplus.annotation.TableName;

@TableName(value="problem")
public class ProblemEntity {
    @TableId(type=IdType.AUTO)
    private Long id;
    private String title;
    private String initSql;
    private String answerSql;

    public Long getId() {
        return this.id;
    }

    public void setId(Long id) {
        this.id = id;
    }

    public String getTitle() {
        return this.title;
    }

    public void setTitle(String title) {
        this.title = title;
    }

    public String getInitSql() {
        return this.initSql;
    }

    public void setInitSql(String initSql) {
        this.initSql = initSql;
    }

    public String getAnswerSql() {
        return this.answerSql;
    }

    public void setAnswerSql(String answerSql) {
        this.answerSql = answerSql;
    }
}

