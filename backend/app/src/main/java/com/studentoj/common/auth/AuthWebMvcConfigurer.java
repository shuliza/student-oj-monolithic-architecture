/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  org.springframework.beans.factory.annotation.Value
 *  org.springframework.context.annotation.Bean
 *  org.springframework.context.annotation.Configuration
 *  org.springframework.web.servlet.HandlerInterceptor
 *  org.springframework.web.servlet.config.annotation.InterceptorRegistry
 *  org.springframework.web.servlet.config.annotation.WebMvcConfigurer
 */
package com.studentoj.common.auth;

import com.studentoj.common.auth.AuthInterceptor;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.web.servlet.HandlerInterceptor;
import org.springframework.web.servlet.config.annotation.InterceptorRegistry;
import org.springframework.web.servlet.config.annotation.WebMvcConfigurer;

@Configuration
public class AuthWebMvcConfigurer
implements WebMvcConfigurer {
    private final String internalSecret;

    public AuthWebMvcConfigurer(@Value(value="${studentoj.auth.internal-secret:student-oj-internal-v1}") String internalSecret) {
        this.internalSecret = internalSecret;
    }

    @Bean
    public AuthInterceptor authInterceptor() {
        return new AuthInterceptor(this.internalSecret);
    }

    public void addInterceptors(InterceptorRegistry registry) {
        registry.addInterceptor((HandlerInterceptor)this.authInterceptor()).addPathPatterns(new String[]{"/api/**"});
    }
}

