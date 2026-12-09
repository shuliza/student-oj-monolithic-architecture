/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  org.springframework.context.annotation.Bean
 *  org.springframework.context.annotation.Configuration
 *  org.springframework.http.client.ClientHttpRequestFactory
 *  org.springframework.http.client.SimpleClientHttpRequestFactory
 *  org.springframework.web.client.RestClient
 */
package com.studentoj.leetcodecrawler.config;

import com.studentoj.leetcodecrawler.config.LeetCodeCrawlerProperties;
import java.time.Duration;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.http.client.ClientHttpRequestFactory;
import org.springframework.http.client.SimpleClientHttpRequestFactory;
import org.springframework.web.client.RestClient;

@Configuration
public class HttpClientConfig {
    @Bean
    RestClient leetCodeRestClient(LeetCodeCrawlerProperties properties) {
        SimpleClientHttpRequestFactory requestFactory = new SimpleClientHttpRequestFactory();
        requestFactory.setConnectTimeout(Duration.ofSeconds(10L));
        requestFactory.setReadTimeout(Duration.ofSeconds(30L));
        return RestClient.builder().requestFactory((ClientHttpRequestFactory)requestFactory).baseUrl(properties.graphqlUrl()).defaultHeader("User-Agent", new String[]{properties.userAgent()}).defaultHeader("Referer", new String[]{properties.baseUrl() + "/problemset/database/"}).defaultHeader("Origin", new String[]{properties.baseUrl()}).build();
    }
}

