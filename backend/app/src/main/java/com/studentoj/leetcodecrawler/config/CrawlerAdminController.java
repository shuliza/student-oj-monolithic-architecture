/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  lombok.Generated
 *  org.springframework.web.bind.annotation.PostMapping
 *  org.springframework.web.bind.annotation.RequestMapping
 *  org.springframework.web.bind.annotation.RestController
 */
package com.studentoj.leetcodecrawler.config;

import com.studentoj.leetcodecrawler.importer.SqlProblemImportService;
import lombok.Generated;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

@RestController
@RequestMapping(value={"/crawler/leetcode"})
public class CrawlerAdminController {
    private final SqlProblemImportService importService;

    @PostMapping(value={"/sync/full"})
    public SqlProblemImportService.SyncResult syncFull() {
        return this.importService.syncAll();
    }

    @PostMapping(value={"/sync/incremental"})
    public SqlProblemImportService.SyncResult syncIncremental() {
        return this.importService.syncIncremental();
    }

    @Generated
    public CrawlerAdminController(SqlProblemImportService importService) {
        this.importService = importService;
    }
}

