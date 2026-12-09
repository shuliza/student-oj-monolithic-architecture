/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.baomidou.mybatisplus.core.mapper.BaseMapper
 *  org.apache.ibatis.annotations.Param
 *  org.apache.ibatis.annotations.Select
 */
package com.studentoj.problem.mapper;

import com.baomidou.mybatisplus.core.mapper.BaseMapper;
import com.studentoj.problem.entity.SubmissionEntity;
import java.util.List;
import java.util.Map;
import org.apache.ibatis.annotations.Param;
import org.apache.ibatis.annotations.Select;

public interface SubmissionMapper
extends BaseMapper<SubmissionEntity> {
    @Select(value={"SELECT s.id AS id,\n       s.user_id AS user_id,\n       s.problem_id AS problem_id,\n       s.status AS status,\n       s.score AS score,\n       s.runtime_ms AS runtime_ms,\n       s.message AS message,\n       s.submitted_at AS submitted_at,\n       p.title AS problem_title,\n       u.real_name AS user_name\nFROM submission s\nLEFT JOIN problem p ON p.id = s.problem_id\nLEFT JOIN user u ON u.id = s.user_id\nLEFT JOIN class_group g ON g.id = u.group_id\nWHERE (#{studentId} IS NULL OR s.user_id = #{studentId})\n  AND (#{groupName} IS NULL OR g.name = #{groupName})\nORDER BY s.submitted_at DESC\nLIMIT 100\n"})
    public List<Map<String, Object>> selectRecent(@Param(value="groupName") String var1, @Param(value="studentId") Long var2);

    @Select(value={"SELECT s.id AS id,\n       s.user_id AS user_id,\n       s.problem_id AS problem_id,\n       s.status AS status,\n       s.score AS score,\n       s.runtime_ms AS runtime_ms,\n       s.message AS message,\n       s.submitted_at AS submitted_at,\n       p.title AS problem_title,\n       u.real_name AS user_name\nFROM submission s\nLEFT JOIN problem p ON p.id = s.problem_id\nLEFT JOIN user u ON u.id = s.user_id\nWHERE s.user_id = #{userId}\n  AND (#{problemId} IS NULL OR s.problem_id = #{problemId})\nORDER BY s.submitted_at DESC\nLIMIT 100\n"})
    public List<Map<String, Object>> selectByUser(@Param(value="userId") Long var1, @Param(value="problemId") Long var2);
}

