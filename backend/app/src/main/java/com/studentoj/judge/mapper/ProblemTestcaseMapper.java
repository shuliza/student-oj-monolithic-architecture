/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.baomidou.mybatisplus.core.mapper.BaseMapper
 *  org.apache.ibatis.annotations.Param
 *  org.apache.ibatis.annotations.Select
 */
package com.studentoj.judge.mapper;

import com.baomidou.mybatisplus.core.mapper.BaseMapper;
import com.studentoj.judge.entity.ProblemTestcaseEntity;
import java.util.List;
import org.apache.ibatis.annotations.Param;
import org.apache.ibatis.annotations.Select;

public interface ProblemTestcaseMapper
extends BaseMapper<ProblemTestcaseEntity> {
    @Select(value={"SELECT id, problem_id, ordinal, init_sql\nFROM problem_testcase\nWHERE problem_id = #{problemId}\nORDER BY ordinal ASC, id ASC\n"})
    public List<ProblemTestcaseEntity> selectByProblem(@Param(value="problemId") Long var1);
}

