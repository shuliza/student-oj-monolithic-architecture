/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.baomidou.mybatisplus.core.mapper.BaseMapper
 *  org.apache.ibatis.annotations.Param
 *  org.apache.ibatis.annotations.Select
 */
package com.studentoj.auth.mapper;

import com.baomidou.mybatisplus.core.mapper.BaseMapper;
import com.studentoj.auth.entity.UserEntity;
import org.apache.ibatis.annotations.Param;
import org.apache.ibatis.annotations.Select;

public interface UserMapper
extends BaseMapper<UserEntity> {
    @Select(value={"SELECT name FROM class_group WHERE id = #{groupId}"})
    public String selectGroupName(@Param(value="groupId") Long var1);
}

