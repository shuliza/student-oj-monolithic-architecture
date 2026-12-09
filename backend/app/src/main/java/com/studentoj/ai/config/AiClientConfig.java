/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  org.springframework.beans.factory.annotation.Value
 *  org.springframework.boot.web.client.RestTemplateBuilder
 *  org.springframework.context.annotation.Bean
 *  org.springframework.context.annotation.Configuration
 *  org.springframework.web.client.RestTemplate
 */
package com.studentoj.ai.config;

import java.time.Duration;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.boot.web.client.RestTemplateBuilder;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.web.client.RestTemplate;

@Configuration
public class AiClientConfig {
    @Bean
    RestTemplate aiRestTemplate(RestTemplateBuilder builder, @Value(value="${studentoj.ai.deepseek.timeout-seconds:20}") int timeoutSeconds) {
        return builder.setConnectTimeout(Duration.ofSeconds(5L)).setReadTimeout(Duration.ofSeconds(timeoutSeconds)).build();
    }
}

