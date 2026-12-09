/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  org.springframework.http.MediaType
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
package com.studentoj.teacher.controller;

import com.studentoj.common.auth.RequireRole;
import com.studentoj.common.auth.Role;
import com.studentoj.teacher.dto.ClassGroupResponse;
import com.studentoj.teacher.dto.ExportRequest;
import com.studentoj.teacher.dto.GroupRequest;
import com.studentoj.teacher.dto.StudentCreateRequest;
import com.studentoj.teacher.dto.StudentResponse;
import com.studentoj.teacher.dto.StudentUpdateRequest;
import com.studentoj.teacher.dto.TeacherAccountResponse;
import com.studentoj.teacher.dto.TeacherCreateRequest;
import com.studentoj.teacher.service.TeacherService;
import java.nio.charset.StandardCharsets;
import java.util.List;
import java.util.Map;
import org.springframework.http.MediaType;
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
@RequestMapping(value={"/api/teacher"})
@RequireRole(value={Role.TEACHER})
public class TeacherController {
    private final TeacherService teacherService;

    public TeacherController(TeacherService teacherService) {
        this.teacherService = teacherService;
    }

    @GetMapping(value={"/students"})
    public List<StudentResponse> students() {
        return this.teacherService.students();
    }

    @PostMapping(value={"/students"})
    public Map<String, Object> createStudent(@RequestBody StudentCreateRequest request) {
        this.teacherService.createStudent(request);
        return Map.of("created", true);
    }

    @PutMapping(value={"/students/{id}"})
    public void updateStudent(@PathVariable(value="id") Long id, @RequestBody StudentUpdateRequest request) {
        this.teacherService.updateStudent(id, request);
    }

    @PutMapping(value={"/students/{id}/status"})
    public void updateStudentStatus(@PathVariable(value="id") Long id, @RequestBody Map<String, String> body) {
        this.teacherService.updateStudentStatus(id, body == null ? null : body.get("status"));
    }

    @DeleteMapping(value={"/students/{id}"})
    public void deleteStudent(@PathVariable(value="id") Long id) {
        this.teacherService.deleteStudent(id);
    }

    @PostMapping(value={"/students/{id}/reset-password"})
    public Map<String, Object> resetStudentPassword(@PathVariable(value="id") Long id, @RequestBody(required=false) Map<String, String> body) {
        String newPassword = body == null ? null : body.get("newPassword");
        this.teacherService.resetStudentPassword(id, newPassword);
        return Map.of("reset", true);
    }

    @GetMapping(value={"/teachers"})
    public List<TeacherAccountResponse> teachers() {
        return this.teacherService.teachers();
    }

    @PostMapping(value={"/teachers"})
    public Map<String, Object> createTeacher(@RequestBody TeacherCreateRequest request) {
        this.teacherService.createTeacher(request);
        return Map.of("created", true);
    }

    @PutMapping(value={"/teachers/{id}/status"})
    public void updateTeacherStatus(@PathVariable(value="id") Long id, @RequestBody Map<String, String> body) {
        this.teacherService.updateTeacherStatus(id, body == null ? null : body.get("status"));
    }

    @PostMapping(value={"/teachers/{id}/reset-password"})
    public Map<String, Object> resetTeacherPassword(@PathVariable(value="id") Long id, @RequestBody(required=false) Map<String, String> body) {
        String newPassword = body == null ? null : body.get("newPassword");
        this.teacherService.resetTeacherPassword(id, newPassword);
        return Map.of("reset", true);
    }

    @GetMapping(value={"/groups"})
    public List<ClassGroupResponse> groups() {
        return this.teacherService.groups();
    }

    @PostMapping(value={"/grades/export"})
    public ResponseEntity<byte[]> exportGrades(@RequestBody ExportRequest request) {
        byte[] bytes = this.teacherService.exportGrades(request);
        boolean csv = TeacherService.isCsv(request == null ? null : request.format());
        String filename = csv ? "student-grades.csv" : "student-grades.xlsx";
        MediaType contentType = csv ? new MediaType("text", "csv", StandardCharsets.UTF_8) : MediaType.parseMediaType((String)"application/vnd.openxmlformats-officedocument.spreadsheetml.sheet");
        return ((ResponseEntity.BodyBuilder)ResponseEntity.ok().contentType(contentType).header("Content-Disposition", new String[]{"attachment; filename=" + filename})).body(bytes);
    }

    @GetMapping(value={"/grades/export/student/{studentId}"}, produces={"application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"})
    public ResponseEntity<byte[]> exportStudentGrades(@PathVariable(value="studentId") Long studentId) {
        byte[] bytes = this.teacherService.exportStudentGrades(studentId);
        return ((ResponseEntity.BodyBuilder)ResponseEntity.ok().header("Content-Disposition", new String[]{"attachment; filename=student-grades.xlsx"})).body(bytes);
    }

    @PostMapping(value={"/groups"})
    public void createGroup(@RequestBody GroupRequest request) {
        this.teacherService.createGroup(request);
    }

    @PutMapping(value={"/groups/{id}"})
    public void updateGroup(@PathVariable(value="id") Long id, @RequestBody GroupRequest request) {
        this.teacherService.updateGroup(id, request);
    }

    @DeleteMapping(value={"/groups/{id}"})
    public void deleteGroup(@PathVariable(value="id") Long id) {
        this.teacherService.deleteGroup(id);
    }

    @GetMapping(value={"/groups/{id}/members"})
    public List<StudentResponse> getGroupMembers(@PathVariable(value="id") Long id) {
        return this.teacherService.getGroupMembers(id);
    }

    @PostMapping(value={"/groups/{id}/members"})
    public void addGroupMembers(@PathVariable(value="id") Long id, @RequestBody List<Long> studentIds) {
        this.teacherService.addGroupMembers(id, studentIds);
    }

    @DeleteMapping(value={"/groups/{id}/members"})
    public void removeGroupMembers(@PathVariable(value="id") Long id, @RequestBody List<Long> studentIds) {
        this.teacherService.removeGroupMembers(id, studentIds);
    }

    @GetMapping(value={"/students/template"}, produces={"application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"})
    public ResponseEntity<byte[]> exportStudentTemplate() {
        byte[] bytes = this.teacherService.exportStudentTemplate();
        return ((ResponseEntity.BodyBuilder)ResponseEntity.ok().header("Content-Disposition", new String[]{"attachment; filename=student-template.xlsx"})).body(bytes);
    }

    @PostMapping(value={"/students/import"})
    public Map<String, Object> importStudents(@RequestParam(value="file") MultipartFile file) {
        int count = this.teacherService.importStudents(file);
        return Map.of("imported", count);
    }

    @GetMapping(value={"/groups/{id}/members/export"}, produces={"application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"})
    public ResponseEntity<byte[]> exportGroupMembers(@PathVariable(value="id") Long id) {
        byte[] bytes = this.teacherService.exportGroupMembers(id);
        return ((ResponseEntity.BodyBuilder)ResponseEntity.ok().header("Content-Disposition", new String[]{"attachment; filename=group-members.xlsx"})).body(bytes);
    }

    @PostMapping(value={"/groups/{id}/members/import"})
    public Map<String, Object> importGroupMembers(@PathVariable(value="id") Long id, @RequestParam(value="file") MultipartFile file) {
        int count = this.teacherService.importGroupMembers(id, file);
        return Map.of("imported", count);
    }
}

