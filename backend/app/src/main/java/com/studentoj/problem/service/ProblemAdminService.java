/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.baomidou.mybatisplus.core.conditions.Wrapper
 *  com.baomidou.mybatisplus.core.conditions.query.QueryWrapper
 *  org.apache.poi.ss.usermodel.Cell
 *  org.apache.poi.ss.usermodel.CellType
 *  org.apache.poi.ss.usermodel.Row
 *  org.apache.poi.ss.usermodel.Sheet
 *  org.apache.poi.xssf.usermodel.XSSFWorkbook
 *  org.springframework.http.HttpStatus
 *  org.springframework.http.HttpStatusCode
 *  org.springframework.stereotype.Service
 *  org.springframework.transaction.annotation.Transactional
 *  org.springframework.web.multipart.MultipartFile
 *  org.springframework.web.server.ResponseStatusException
 */
package com.studentoj.problem.service;

import com.baomidou.mybatisplus.core.conditions.Wrapper;
import com.baomidou.mybatisplus.core.conditions.query.QueryWrapper;
import com.studentoj.common.web.HtmlSanitizer;
import com.studentoj.problem.dto.ProblemAdminPageResponse;
import com.studentoj.problem.dto.ProblemAdminResponse;
import com.studentoj.problem.dto.ProblemSaveRequest;
import com.studentoj.problem.entity.ProblemEntity;
import com.studentoj.problem.entity.ProblemTestcaseCount;
import com.studentoj.problem.entity.ProblemTestcaseEntity;
import com.studentoj.problem.mapper.ProblemMapper;
import com.studentoj.problem.mapper.ProblemTestcaseMapper;
import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.time.LocalDateTime;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.regex.Pattern;
import org.apache.poi.ss.usermodel.Cell;
import org.apache.poi.ss.usermodel.CellType;
import org.apache.poi.ss.usermodel.Row;
import org.apache.poi.ss.usermodel.Sheet;
import org.apache.poi.xssf.usermodel.XSSFWorkbook;
import org.springframework.http.HttpStatus;
import org.springframework.http.HttpStatusCode;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.multipart.MultipartFile;
import org.springframework.web.server.ResponseStatusException;

@Service
public class ProblemAdminService {
    private static final Pattern QUERY_ANSWER = Pattern.compile("^\\s*(?:\\(\\s*)*(?:SELECT|WITH)\\b", 2);
    private final ProblemMapper problemMapper;
    private final ProblemTestcaseMapper testcaseMapper;
    private static final String[] IMPORT_COLS = new String[]{"\u6807\u9898", "\u96be\u5ea6", "\u6807\u7b7e", "\u63cf\u8ff0", "\u8f93\u5165\u7ed3\u6784", "\u671f\u671b\u8f93\u51fa", "\u53c2\u8003\u7b54\u6848SQL", "\u57fa\u7840\u6d4b\u8bd5\u96c6SQL", "\u8fb9\u754c\u6d4b\u8bd5\u96c6\u4e00SQL", "\u8fb9\u754c\u6d4b\u8bd5\u96c6\u4e8cSQL"};

    public ProblemAdminService(ProblemMapper problemMapper, ProblemTestcaseMapper testcaseMapper) {
        this.problemMapper = problemMapper;
        this.testcaseMapper = testcaseMapper;
    }

    public List<ProblemAdminResponse> list() {
        List<ProblemEntity> problems = this.problemMapper.selectList(new QueryWrapper<ProblemEntity>().orderByAsc("id"));
        Map<Long, Integer> testcaseCounts = this.testcaseCounts(problems);
        return problems.stream().map(p -> this.toResponse((ProblemEntity)p, false, testcaseCounts.getOrDefault(p.getId(), 0))).toList();
    }

    public ProblemAdminPageResponse page(int requestedPage, int requestedSize, String keyword) {
        int page = Math.max(1, requestedPage);
        int size = Math.min(100, Math.max(1, requestedSize));
        String value = keyword == null ? "" : keyword.trim();
        QueryWrapper<ProblemEntity> condition = new QueryWrapper<>();
        if (!value.isEmpty()) {
            condition.and(wrapper -> {
                if (value.matches("\\d+")) {
                    wrapper.eq("id", Long.parseLong(value));
                }
                wrapper.or().like("title", value);
            });
        }
        long total = problemMapper.selectCount(condition);
        int offset = (page - 1) * size;
        List<ProblemEntity> pageItems = total <= offset
                ? List.of()
                : problemMapper.selectList(condition.clone()
                        .select("id", "title", "difficulty", "tags", "status")
                        .orderByAsc("id")
                        .last("LIMIT " + size + " OFFSET " + offset));
        Map<Long, Integer> testcaseCounts = testcaseCounts(pageItems);
        List<ProblemAdminResponse> items = pageItems.stream()
                .map(p -> toResponse(p, false, testcaseCounts.getOrDefault(p.getId(), 0)))
                .toList();
        return new ProblemAdminPageResponse(items, total, page, size);
    }

    public ProblemAdminResponse detail(Long id) {
        ProblemEntity entity = (ProblemEntity)this.problemMapper.selectById(id);
        if (entity == null) {
            throw new ResponseStatusException((HttpStatusCode)HttpStatus.NOT_FOUND, "\u9898\u76ee\u4e0d\u5b58\u5728");
        }
        return this.toResponse(entity, true, 0);
    }

    @Transactional
    public ProblemAdminResponse create(ProblemSaveRequest request) {
        this.validate(request);
        ProblemEntity entity = new ProblemEntity();
        this.applyRequest(entity, request);
        entity.setCreatedAt(LocalDateTime.now());
        entity.setUpdatedAt(LocalDateTime.now());
        this.problemMapper.insert(entity);
        this.saveTestcases(entity.getId(), request.testcases());
        this.syncFirstTestcaseToProblem(entity, request.testcases());
        return this.detail(entity.getId());
    }

    @Transactional
    public ProblemAdminResponse update(Long id, ProblemSaveRequest request) {
        ProblemEntity entity = (ProblemEntity)this.problemMapper.selectById(id);
        if (entity == null) {
            throw new ResponseStatusException((HttpStatusCode)HttpStatus.NOT_FOUND, "\u9898\u76ee\u4e0d\u5b58\u5728");
        }
        this.validate(request);
        this.applyRequest(entity, request);
        entity.setUpdatedAt(LocalDateTime.now());
        this.problemMapper.updateById(entity);
        this.testcaseMapper.deleteByProblem(id);
        this.saveTestcases(id, request.testcases());
        this.syncFirstTestcaseToProblem(entity, request.testcases());
        return this.detail(id);
    }

    public void delete(Long id) {
        ProblemEntity entity = (ProblemEntity)this.problemMapper.selectById(id);
        if (entity == null) {
            throw new ResponseStatusException((HttpStatusCode)HttpStatus.NOT_FOUND, "\u9898\u76ee\u4e0d\u5b58\u5728");
        }
        entity.setStatus(0);
        entity.setUpdatedAt(LocalDateTime.now());
        this.problemMapper.updateById(entity);
    }

    private void validate(ProblemSaveRequest request) {
        boolean active;
        if (request == null || request.title() == null || request.title().isBlank()) {
            throw new ResponseStatusException((HttpStatusCode)HttpStatus.BAD_REQUEST, "\u9898\u76ee\u6807\u9898\u4e0d\u80fd\u4e3a\u7a7a");
        }
        if (request.answerSql() == null || request.answerSql().isBlank()) {
            throw new ResponseStatusException((HttpStatusCode)HttpStatus.BAD_REQUEST, "\u53c2\u8003\u7b54\u6848 SQL \u4e0d\u80fd\u4e3a\u7a7a");
        }
        if (!QUERY_ANSWER.matcher(request.answerSql()).find()) {
            throw new ResponseStatusException((HttpStatusCode)HttpStatus.BAD_REQUEST, "\u9898\u76ee\u53c2\u8003\u7b54\u6848\u5fc5\u987b\u662f SELECT/WITH \u67e5\u8be2");
        }
        List<String> datasets = request.testcases();
        boolean bl = active = request.status() == null || request.status() == 1;
        if (datasets == null || datasets.isEmpty() || datasets.size() > 3 || datasets.stream().anyMatch(sql -> sql == null || sql.isBlank()) || active && datasets.size() != 3) {
            throw new ResponseStatusException((HttpStatusCode)HttpStatus.BAD_REQUEST, "\u53d1\u5e03\u9898\u76ee\u9700\u8981\u6070\u597d\u4e09\u4e2a\u975e\u7a7a\u6d4b\u8bd5\u96c6\uff1a\u57fa\u7840\u6d4b\u8bd5\u96c6\u3001\u8fb9\u754c\u6d4b\u8bd5\u96c6\u4e00\u3001\u8fb9\u754c\u6d4b\u8bd5\u96c6\u4e8c\uff1b\u8349\u7a3f\u53ef\u6682\u5b58\u4e00\u81f3\u4e09\u4e2a\u3002");
        }
        if (datasets.stream().map(String::trim).distinct().count() != (long)datasets.size()) {
            throw new ResponseStatusException((HttpStatusCode)HttpStatus.BAD_REQUEST, "\u6d4b\u8bd5\u96c6\u4e0d\u80fd\u91cd\u590d\uff0c\u8bf7\u8bbe\u8ba1\u4e0d\u540c\u7684\u8fb9\u754c\u6570\u636e\u3002");
        }
    }

    private void applyRequest(ProblemEntity entity, ProblemSaveRequest request) {
        entity.setTitle(request.title().trim());
        entity.setDifficulty(this.normalizeDifficulty(request.difficulty()));
        entity.setTags(request.tags() == null ? "" : String.join((CharSequence)",", request.tags().stream().filter(t -> t != null && !t.isBlank()).map(String::trim).toList()));
        entity.setDescription(HtmlSanitizer.cleanDescription(request.description()));
        entity.setSampleInput(request.sampleInput() == null ? "" : request.sampleInput());
        entity.setSampleOutput(request.sampleOutput() == null ? "" : request.sampleOutput());
        entity.setAnswerSql(request.answerSql().trim());
        entity.setStatus(request.status() == null ? 1 : request.status());
    }

    private void saveTestcases(Long problemId, List<String> testcases) {
        if (testcases == null) {
            return;
        }
        int ordinal = 1;
        for (String sql : testcases) {
            if (sql == null || sql.isBlank()) continue;
            ProblemTestcaseEntity tc = new ProblemTestcaseEntity();
            tc.setProblemId(problemId);
            tc.setOrdinal(ordinal++);
            tc.setInitSql(sql.trim());
            tc.setCreatedAt(LocalDateTime.now());
            this.testcaseMapper.insert(tc);
        }
    }

    private void syncFirstTestcaseToProblem(ProblemEntity entity, List<String> testcases) {
        if (testcases == null) {
            return;
        }
        String first = testcases.stream().filter(s -> s != null && !s.isBlank()).findFirst().orElse(null);
        if (first != null) {
            entity.setInitSql(first.trim());
            this.problemMapper.updateById(entity);
        }
    }

    private List<String> splitTags(String tags) {
        if (tags == null || tags.isBlank()) {
            return List.of();
        }
        return Arrays.stream(tags.split(",")).map(String::trim).filter(s -> !s.isEmpty()).toList();
    }

    private String normalizeDifficulty(String raw) {
        String up;
        if (raw == null || raw.isBlank()) {
            return "EASY";
        }
        return switch (up = raw.trim().toUpperCase()) {
            case "EASY", "MEDIUM", "HARD" -> up;
            case "\u7b80\u5355" -> "EASY";
            case "\u4e2d\u7b49" -> "MEDIUM";
            case "\u56f0\u96be" -> "HARD";
            default -> "EASY";
        };
    }

    private Map<Long, Integer> testcaseCounts(List<ProblemEntity> problems) {
        if (problems.isEmpty()) {
            return Map.of();
        }
        List<Long> ids = problems.stream().map(ProblemEntity::getId).toList();
        HashMap<Long, Integer> counts = new HashMap<Long, Integer>();
        for (ProblemTestcaseCount row : this.testcaseMapper.selectCountsByProblemIds(ids)) {
            counts.put(row.getProblemId(), row.getTestcaseCount());
        }
        for (ProblemEntity problem : problems) {
            if (counts.containsKey(problem.getId()) || problem.getInitSql() == null || problem.getInitSql().isBlank()) continue;
            counts.put(problem.getId(), 1);
        }
        return counts;
    }

    private ProblemAdminResponse toResponse(ProblemEntity entity, boolean includeTestcases, int countHint) {
        ArrayList<String> testcases = new ArrayList<String>();
        if (includeTestcases) {
            this.testcaseMapper.selectByProblem(entity.getId()).forEach(tc -> testcases.add(tc.getInitSql()));
            if (testcases.isEmpty() && entity.getInitSql() != null && !entity.getInitSql().isBlank()) {
                testcases.add(entity.getInitSql());
            }
        }
        return new ProblemAdminResponse(entity.getId(), entity.getTitle(), entity.getDifficulty(), this.splitTags(entity.getTags()), HtmlSanitizer.cleanDescription(entity.getDescription()), entity.getSampleInput(), entity.getSampleOutput(), entity.getAnswerSql(), testcases, includeTestcases ? testcases.size() : countHint, entity.getStatus(), null, null);
    }

    /*
     * Enabled aggressive exception aggregation
     */
    public byte[] exportTemplate() {
        try (XSSFWorkbook wb = new XSSFWorkbook();){
            byte[] byArray;
            try (ByteArrayOutputStream out = new ByteArrayOutputStream();){
                Sheet sheet = wb.createSheet("\u9898\u76ee\u5bfc\u5165\u6a21\u677f");
                Row header = sheet.createRow(0);
                for (int i = 0; i < IMPORT_COLS.length; ++i) {
                    header.createCell(i).setCellValue(IMPORT_COLS[i]);
                }
                Row example = sheet.createRow(1);
                example.createCell(0).setCellValue("\u67e5\u8be2\u9ad8\u5206\u5b66\u751f\u540d\u5355");
                example.createCell(1).setCellValue("EASY");
                example.createCell(2).setCellValue("SELECT,WHERE");
                example.createCell(3).setCellValue("\u4ece student \u4e0e score \u8868\u4e2d\u67e5\u8be2\u6210\u7ee9\u4e0d\u4f4e\u4e8e 80 \u5206\u7684\u8bb0\u5f55\u3002");
                example.createCell(4).setCellValue("student(id, name), score(student_id, course, score)");
                example.createCell(5).setCellValue("name | course | score");
                example.createCell(6).setCellValue("SELECT s.name, c.course, c.score FROM student s JOIN score c ON s.id = c.student_id WHERE c.score >= 80;");
                String schema = "CREATE TABLE student(id INT PRIMARY KEY, name VARCHAR(32)); CREATE TABLE score(student_id INT, course VARCHAR(32), score INT); ";
                example.createCell(7).setCellValue(schema + "INSERT INTO student VALUES (1,'\u5f20\u4e09'); INSERT INTO score VALUES (1,'SQL',85);");
                example.createCell(8).setCellValue(schema + "INSERT INTO student VALUES (1,'\u9608\u503c\u5b66\u751f'); INSERT INTO score VALUES (1,'\u6570\u5b66',79),(1,'SQL',80),(1,'\u82f1\u8bed',81);");
                example.createCell(9).setCellValue(schema + "INSERT INTO student VALUES (1,'\u540c\u540d\u5b66\u751f'),(2,'\u540c\u540d\u5b66\u751f'),(3,'\u65e0\u6210\u7ee9'); INSERT INTO score VALUES (1,'SQL',100),(2,'SQL',100),(2,'\u6570\u5b66',0);");
                int[] widths = new int[]{28, 12, 22, 48, 40, 32, 56, 56, 56, 56};
                for (int i = 0; i < widths.length; ++i) {
                    sheet.setColumnWidth(i, Math.min(widths[i], 255) * 256);
                }
                sheet.createFreezePane(0, 1);
                wb.write((OutputStream)out);
                byArray = out.toByteArray();
            }
            return byArray;
        }
        catch (IOException e) {
            throw new ResponseStatusException((HttpStatusCode)HttpStatus.INTERNAL_SERVER_ERROR, "\u751f\u6210\u6a21\u677f\u5931\u8d25");
        }
    }

    @Transactional
    public int importProblems(MultipartFile file) {
        if (file == null || file.isEmpty()) {
            throw new ResponseStatusException((HttpStatusCode)HttpStatus.BAD_REQUEST, "\u8bf7\u4e0a\u4f20\u6587\u4ef6");
        }
        int count = 0;
        try (InputStream is = file.getInputStream();
             XSSFWorkbook wb = new XSSFWorkbook(is);){
            Sheet sheet = wb.getSheetAt(0);
            for (int i = 1; i <= sheet.getLastRowNum(); ++i) {
                Row row = sheet.getRow(i);
                if (row == null) continue;
                String title = this.cellStr(row.getCell(0));
                String answerSql = this.cellStr(row.getCell(6));
                String initSql = this.cellStr(row.getCell(7));
                if (title.isEmpty() || answerSql.isEmpty() || initSql.isEmpty()) continue;
                String edgeOne = this.cellStr(row.getCell(8));
                String edgeTwo = this.cellStr(row.getCell(9));
                if (edgeOne.isEmpty() || edgeTwo.isEmpty()) {
                    throw new ResponseStatusException((HttpStatusCode)HttpStatus.BAD_REQUEST, "\u7b2c " + (i + 1) + " \u884c\u7f3a\u5c11\u8fb9\u754c\u6d4b\u8bd5\u96c6\uff0c\u8bf7\u4f7f\u7528\u5305\u542b\u4e09\u4e2a\u6d4b\u8bd5\u96c6\u7684\u65b0\u6a21\u677f\u3002");
                }
                ProblemSaveRequest req = new ProblemSaveRequest(title, this.cellStr(row.getCell(1)), this.splitTags(this.cellStr(row.getCell(2))), this.cellStr(row.getCell(3)), this.cellStr(row.getCell(4)), this.cellStr(row.getCell(5)), answerSql, List.of(initSql, edgeOne, edgeTwo), 1);
                try {
                    this.create(req);
                    ++count;
                    continue;
                }
                catch (ResponseStatusException e) {
                    throw new ResponseStatusException(e.getStatusCode(), "\u7b2c " + (i + 1) + " \u884c\u5bfc\u5165\u5931\u8d25\uff1a" + e.getReason(), (Throwable)e);
                }
                catch (Exception e) {
                    throw new ResponseStatusException((HttpStatusCode)HttpStatus.INTERNAL_SERVER_ERROR, "\u7b2c " + (i + 1) + " \u884c\u4fdd\u5b58\u5931\u8d25\uff0c\u6574\u4efd\u5bfc\u5165\u5df2\u56de\u6eda\uff0c\u8bf7\u91cd\u8bd5\u3002", (Throwable)e);
                }
            }
        }
        catch (IOException e) {
            throw new ResponseStatusException((HttpStatusCode)HttpStatus.BAD_REQUEST, "\u6587\u4ef6\u89e3\u6790\u5931\u8d25");
        }
        return count;
    }

    private String cellStr(Cell cell) {
        if (cell == null) {
            return "";
        }
        if (cell.getCellType() == CellType.STRING) {
            return cell.getStringCellValue().trim();
        }
        if (cell.getCellType() == CellType.NUMERIC) {
            return String.valueOf((long)cell.getNumericCellValue());
        }
        return "";
    }
}

