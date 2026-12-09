/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  org.apache.ibatis.annotations.Delete
 *  org.apache.ibatis.annotations.Insert
 *  org.apache.ibatis.annotations.Mapper
 *  org.apache.ibatis.annotations.Param
 *  org.apache.ibatis.annotations.Select
 */
package com.studentoj.judge.mapper;

import org.apache.ibatis.annotations.Delete;
import org.apache.ibatis.annotations.Insert;
import org.apache.ibatis.annotations.Mapper;
import org.apache.ibatis.annotations.Param;
import org.apache.ibatis.annotations.Select;

@Mapper
public interface JudgeDetailMapper {
    @Insert(value={"INSERT INTO submission_judge_detail(submission_id, result_json) VALUES(#{id}, #{json}) ON DUPLICATE KEY UPDATE result_json = #{json}"})
    public void save(@Param(value="id") Long var1, @Param(value="json") String var2);

    @Select(value={"SELECT result_json FROM submission_judge_detail WHERE submission_id = #{id}"})
    public String select(@Param(value="id") Long var1);

    @Delete(value={"DELETE FROM submission_judge_detail WHERE submission_id = #{id}"})
    public void delete(@Param(value="id") Long var1);
}

