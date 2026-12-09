/*
 * Decompiled with CFR 0.152.
 */
package com.studentoj.common.auth;

import com.studentoj.common.auth.Role;
import java.lang.annotation.ElementType;
import java.lang.annotation.Retention;
import java.lang.annotation.RetentionPolicy;
import java.lang.annotation.Target;

@Target(value={ElementType.TYPE, ElementType.METHOD})
@Retention(value=RetentionPolicy.RUNTIME)
public @interface RequireRole {
    public Role[] value();
}

