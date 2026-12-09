/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.baomidou.mybatisplus.core.mapper.BaseMapper
 *  org.apache.ibatis.annotations.Delete
 *  org.apache.ibatis.annotations.Param
 *  org.apache.ibatis.annotations.Select
 */
package com.studentoj.problem.mapper;

import com.baomidou.mybatisplus.core.mapper.BaseMapper;
import com.studentoj.problem.entity.ProblemTestcaseCount;
import com.studentoj.problem.entity.ProblemTestcaseEntity;
import java.util.List;
import org.apache.ibatis.annotations.Delete;
import org.apache.ibatis.annotations.Param;
import org.apache.ibatis.annotations.Select;

public interface ProblemTestcaseMapper
extends BaseMapper<ProblemTestcaseEntity> {
    @Select(value={"SELECT id, problem_id, ordinal, init_sql, created_at\nFROM problem_testcase\nWHERE problem_id = #{problemId}\nORDER BY ordinal ASC, id ASC\n"})
    public List<ProblemTestcaseEntity> selectByProblem(@Param(value="problemId") Long var1);

    @Select(value={"<script>\nSELECT problem_id AS problemId, COUNT(*) AS testcaseCount\nFROM problem_testcase\nWHERE problem_id IN\n<foreach collection='problemIds' item='id' open='(' separator=',' close=')'>#{id}</foreach>\nGROUP BY problem_id\n</script>\n"})
    public List<ProblemTestcaseCount> selectCountsByProblemIds(@Param(value="problemIds") List<Long> var1);

    @Delete(value={"DELETE FROM problem_testcase WHERE problem_id = #{problemId}"})
    public int deleteByProblem(@Param(value="problemId") Long var1);
}

