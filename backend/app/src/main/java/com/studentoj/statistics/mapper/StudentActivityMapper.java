/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.baomidou.mybatisplus.core.conditions.Wrapper
 *  com.baomidou.mybatisplus.core.conditions.query.QueryWrapper
 *  com.baomidou.mybatisplus.core.mapper.BaseMapper
 *  org.apache.ibatis.annotations.Insert
 *  org.apache.ibatis.annotations.Param
 *  org.apache.ibatis.annotations.Update
 */
package com.studentoj.statistics.mapper;

import com.baomidou.mybatisplus.core.conditions.Wrapper;
import com.baomidou.mybatisplus.core.conditions.query.QueryWrapper;
import com.baomidou.mybatisplus.core.mapper.BaseMapper;
import com.studentoj.statistics.entity.StudentActivityEntity;
import java.time.LocalDate;
import org.apache.ibatis.annotations.Insert;
import org.apache.ibatis.annotations.Param;
import org.apache.ibatis.annotations.Update;

public interface StudentActivityMapper
extends BaseMapper<StudentActivityEntity> {
    @Insert(value={"INSERT IGNORE INTO processed_judge_event(submission_id) VALUES(#{submissionId})"})
    public int markProcessed(@Param(value="submissionId") Long var1);

    @Update(value={"INSERT INTO student_activity(user_id, activity_date, submission_count, accepted_count) VALUES(#{userId}, #{date}, 1, #{acceptedCount}) ON DUPLICATE KEY UPDATE submission_count = submission_count + 1, accepted_count = accepted_count + #{acceptedCount}"})
    public int upsertIncrement(@Param(value="userId") Long var1, @Param(value="date") LocalDate var2, @Param(value="acceptedCount") int var3);

    default public StudentActivityEntity findByUserAndDate(Long userId, LocalDate date) {
        return (StudentActivityEntity)this.selectOne((Wrapper)((QueryWrapper)((QueryWrapper)new QueryWrapper().eq((Object)"user_id", (Object)userId)).eq((Object)"activity_date", (Object)date)).last("LIMIT 1"));
    }
}

