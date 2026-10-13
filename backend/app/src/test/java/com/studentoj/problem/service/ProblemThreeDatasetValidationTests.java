package com.studentoj.problem.service;

import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.Mockito.*;

import com.studentoj.problem.dto.ProblemSaveRequest;
import com.studentoj.problem.mapper.ProblemMapper;
import com.studentoj.problem.mapper.ProblemTestcaseMapper;
import java.io.ByteArrayInputStream;
import java.io.ByteArrayOutputStream;
import java.util.List;
import org.apache.poi.xssf.usermodel.XSSFWorkbook;
import org.junit.jupiter.api.Test;
import org.springframework.mock.web.MockMultipartFile;
import org.springframework.web.server.ResponseStatusException;

class ProblemThreeDatasetValidationTests {
    @Test
    void activeProblemCannotBePublishedWithOnlyBasicDataset() {
        ProblemMapper mapper = mock(ProblemMapper.class);
        ProblemAdminService service = new ProblemAdminService(mapper, mock(ProblemTestcaseMapper.class));
        var error = assertThrows(ResponseStatusException.class,
                () -> service.create(request(List.of("basic"), 1)));
        assertEquals(400, error.getStatusCode().value());
        verifyNoInteractions(mapper);
    }

    @Test
    void threeCopiesOfTheSameDatasetAreRejected() {
        ProblemMapper mapper = mock(ProblemMapper.class);
        ProblemAdminService service = new ProblemAdminService(mapper, mock(ProblemTestcaseMapper.class));
        var error = assertThrows(ResponseStatusException.class,
                () -> service.create(request(List.of("basic", " basic ", "basic"), 1)));
        assertEquals(400, error.getStatusCode().value());
        assertTrue(error.getReason().contains("重复"));
        verifyNoInteractions(mapper);
    }

    @Test
    void exportedTemplateContainsBothBoundariesAndCompleteSchema() throws Exception {
        ProblemAdminService service = new ProblemAdminService(mock(ProblemMapper.class), mock(ProblemTestcaseMapper.class));
        try (XSSFWorkbook workbook = new XSSFWorkbook(new ByteArrayInputStream(service.exportTemplate()))) {
            var sheet = workbook.getSheetAt(0);
            assertEquals(10, sheet.getRow(0).getLastCellNum());
            assertEquals("边界测试集二SQL", sheet.getRow(0).getCell(9).getStringCellValue());
            for (int column = 7; column <= 9; column++) {
                String sql = sheet.getRow(1).getCell(column).getStringCellValue();
                assertTrue(sql.contains("CREATE TABLE student"));
                assertTrue(sql.contains("CREATE TABLE score"));
            }
        }
    }

    @Test
    void oldSingleDatasetImportGivesActionableErrorInsteadOfPublishingIncompleteQuestion() throws Exception {
        ProblemMapper mapper = mock(ProblemMapper.class);
        ProblemAdminService service = new ProblemAdminService(mapper, mock(ProblemTestcaseMapper.class));
        try (XSSFWorkbook workbook = new XSSFWorkbook(); ByteArrayOutputStream bytes = new ByteArrayOutputStream()) {
            var row = workbook.createSheet("import").createRow(1);
            row.createCell(0).setCellValue("legacy");
            row.createCell(6).setCellValue("SELECT id FROM t");
            row.createCell(7).setCellValue("CREATE TABLE t(id INT)");
            workbook.write(bytes);
            var file = new MockMultipartFile("file", "legacy.xlsx", "application/octet-stream", bytes.toByteArray());
            var error = assertThrows(ResponseStatusException.class, () -> service.importProblems(file));
            assertEquals(400, error.getStatusCode().value());
            assertTrue(error.getReason().contains("第 2 行"));
            verifyNoInteractions(mapper);
        }
    }

    @Test
    void failedTestcaseInsertMustAbortImportRatherThanCommitPartialProblem() throws Exception {
        ProblemMapper mapper = mock(ProblemMapper.class);
        ProblemTestcaseMapper cases = mock(ProblemTestcaseMapper.class);
        doThrow(new IllegalStateException("testcase storage failed")).when(cases)
                .insert(any(com.studentoj.problem.entity.ProblemTestcaseEntity.class));
        ProblemAdminService service = new ProblemAdminService(mapper, cases);
        var file = new MockMultipartFile("file", "cases.xlsx", "application/octet-stream", service.exportTemplate());
        var error = assertThrows(ResponseStatusException.class, () -> service.importProblems(file));
        assertEquals(500, error.getStatusCode().value());
        assertTrue(error.getReason().contains("第 2 行"));
        verify(mapper).insert(any(com.studentoj.problem.entity.ProblemEntity.class));
    }

    private ProblemSaveRequest request(List<String> cases, int status) {
        return new ProblemSaveRequest("Test", "EASY", List.of(), "", "", "",
                "SELECT id FROM t", cases, status);
    }
}
