/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  lombok.Generated
 *  org.slf4j.Logger
 *  org.slf4j.LoggerFactory
 *  org.springframework.boot.ApplicationArguments
 *  org.springframework.boot.ApplicationRunner
 *  org.springframework.scheduling.annotation.Scheduled
 *  org.springframework.stereotype.Component
 */
package com.studentoj.leetcodecrawler.scheduler;

import com.studentoj.leetcodecrawler.config.LeetCodeCrawlerProperties;
import com.studentoj.leetcodecrawler.importer.SqlProblemImportService;
import lombok.Generated;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.boot.ApplicationArguments;
import org.springframework.boot.ApplicationRunner;
import org.springframework.scheduling.annotation.Scheduled;
import org.springframework.stereotype.Component;

@Component
public class SyncScheduler
implements ApplicationRunner {
    @Generated
    private static final Logger log = LoggerFactory.getLogger(SyncScheduler.class);
    private final SqlProblemImportService importService;
    private final LeetCodeCrawlerProperties properties;

    public void run(ApplicationArguments args) {
        if (this.properties.enabled() && this.properties.syncOnStartup()) {
            this.importService.syncIncremental();
        }
    }

    @Scheduled(cron="${leetcode.crawler.scheduled-cron:0 0 2 * * ?}")
    public void scheduledSync() {
        if (!this.properties.enabled()) {
            log.info("LeetCode crawler disabled, skip scheduled sync");
            return;
        }
        this.importService.syncIncremental();
    }

    @Generated
    public SyncScheduler(SqlProblemImportService importService, LeetCodeCrawlerProperties properties) {
        this.importService = importService;
        this.properties = properties;
    }
}

