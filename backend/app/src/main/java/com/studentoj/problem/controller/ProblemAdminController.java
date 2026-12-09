/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  org.springframework.http.ResponseEntity
 *  org.springframework.http.ResponseEntity$BodyBuilder
 *  org.springframework.web.bind.annotation.DeleteMapping
 *  org.springframework.web.bind.annotation.GetMapping
 *  org.springframework.web.bind.annotation.PathVariable
 *  org.springframework.web.bind.annotation.PostMapping
 *  org.springframework.web.bind.annotation.PutMapping
 *  org.springframework.web.bind.annotation.RequestBody
 *  org.springframework.web.bind.annotation.RequestMapping
 *  org.springframework.web.bind.annotation.RequestParam
 *  org.springframework.web.bind.annotation.RestController
 *  org.springframework.web.multipart.MultipartFile
 */
package com.studentoj.problem.controller;

import com.studentoj.common.auth.RequireRole;
import com.studentoj.common.auth.Role;
import com.studentoj.problem.dto.ProblemAdminPageResponse;
import com.studentoj.problem.dto.ProblemAdminResponse;
import com.studentoj.problem.dto.ProblemSaveRequest;
import com.studentoj.problem.service.ProblemAdminService;
import java.util.List;
import java.util.Map;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.DeleteMapping;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.PutMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;
import org.springframework.web.multipart.MultipartFile;

@RestController
@RequestMapping(value={"/api/problem/admin"})
@RequireRole(value={Role.TEACHER})
public class ProblemAdminController {
    private final ProblemAdminService adminService;

    public ProblemAdminController(ProblemAdminService adminService) {
        this.adminService = adminService;
    }

    @GetMapping(value={"/list"})
    public List<ProblemAdminResponse> list() {
        return this.adminService.list();
    }

    @GetMapping(value={"/page"})
    public ProblemAdminPageResponse page(@RequestParam(value="page", defaultValue="1") int page, @RequestParam(value="size", defaultValue="20") int size, @RequestParam(value="keyword", required=false) String keyword) {
        return this.adminService.page(page, size, keyword);
    }

    @GetMapping(value={"/{id}"})
    public ProblemAdminResponse detail(@PathVariable Long id) {
        return this.adminService.detail(id);
    }

    @PostMapping
    public ProblemAdminResponse create(@RequestBody ProblemSaveRequest request) {
        return this.adminService.create(request);
    }

    @PutMapping(value={"/{id}"})
    public ProblemAdminResponse update(@PathVariable Long id, @RequestBody ProblemSaveRequest request) {
        return this.adminService.update(id, request);
    }

    @DeleteMapping(value={"/{id}"})
    public void delete(@PathVariable Long id) {
        this.adminService.delete(id);
    }

    @GetMapping(value={"/template"}, produces={"application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"})
    public ResponseEntity<byte[]> template() {
        byte[] bytes = this.adminService.exportTemplate();
        return ((ResponseEntity.BodyBuilder)ResponseEntity.ok().header("Content-Disposition", new String[]{"attachment; filename=problem-template.xlsx"})).body(bytes);
    }

    @PostMapping(value={"/import"})
    public Map<String, Object> importProblems(@RequestParam(value="file") MultipartFile file) {
        return Map.of("imported", this.adminService.importProblems(file));
    }
}

