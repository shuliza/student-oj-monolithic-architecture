package com.studentoj.judge.mapper;

import org.apache.ibatis.annotations.Delete;
import org.apache.ibatis.annotations.Insert;
import org.apache.ibatis.annotations.Mapper;
import org.apache.ibatis.annotations.Param;
import org.apache.ibatis.annotations.Select;

@Mapper
public interface JudgeDetailMapper {
    @Insert("INSERT INTO submission_judge_detail(submission_id, result_json) VALUES(#{id}, #{json}) "
            + "ON DUPLICATE KEY UPDATE result_json = #{json}")
    void save(@Param("id") Long id, @Param("json") String json);

    @Select("SELECT result_json FROM submission_judge_detail WHERE submission_id = #{id}")
    String select(@Param("id") Long id);

    @Delete("DELETE FROM submission_judge_detail WHERE submission_id = #{id}")
    void delete(@Param("id") Long id);
}
