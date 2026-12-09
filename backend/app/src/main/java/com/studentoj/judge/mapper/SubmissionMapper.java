/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.baomidou.mybatisplus.core.mapper.BaseMapper
 *  org.apache.ibatis.annotations.Param
 *  org.apache.ibatis.annotations.Update
 */
package com.studentoj.judge.mapper;

import com.baomidou.mybatisplus.core.mapper.BaseMapper;
import com.studentoj.judge.entity.SubmissionEntity;
import org.apache.ibatis.annotations.Param;
import org.apache.ibatis.annotations.Update;

public interface SubmissionMapper
extends BaseMapper<SubmissionEntity> {
    @Update(value={"UPDATE submission SET status = #{status}, score = #{score}, runtime_ms = #{runtimeMs}, message = #{message} WHERE id = #{id}"})
    public int updateResult(@Param(value="id") Long var1, @Param(value="status") String var2, @Param(value="score") int var3, @Param(value="runtimeMs") int var4, @Param(value="message") String var5);
}

