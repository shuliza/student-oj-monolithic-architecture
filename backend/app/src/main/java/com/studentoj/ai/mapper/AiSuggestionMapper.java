/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.baomidou.mybatisplus.core.mapper.BaseMapper
 *  org.apache.ibatis.annotations.Param
 *  org.apache.ibatis.annotations.Select
 */
package com.studentoj.ai.mapper;

import com.baomidou.mybatisplus.core.mapper.BaseMapper;
import com.studentoj.ai.entity.AiSuggestionEntity;
import java.util.List;
import org.apache.ibatis.annotations.Param;
import org.apache.ibatis.annotations.Select;

public interface AiSuggestionMapper
extends BaseMapper<AiSuggestionEntity> {
    @Select(value={"SELECT id, user_id, submission_id, problem_id, suggestion, created_at\nFROM ai_suggestion\nWHERE user_id = #{userId}\n  AND problem_id = #{problemId}\nORDER BY created_at DESC\nLIMIT 5\n"})
    public List<AiSuggestionEntity> selectLatestByUserAndProblem(@Param(value="userId") Long var1, @Param(value="problemId") Long var2);
}

