package com.studentoj.judge.service;

import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.Mockito.*;

import com.fasterxml.jackson.databind.ObjectMapper;
import com.studentoj.judge.dto.TestcaseResult;
import com.studentoj.judge.mapper.JudgeDetailMapper;
import java.util.List;
import java.util.Map;
import org.junit.jupiter.api.Test;
import org.mockito.ArgumentCaptor;

class JudgeDetailStoreTests {
    @Test
    void failureSurvivesSerializationAndSuccessNeverLoadsStaleDetails() {
        JudgeDetailMapper mapper = mock(JudgeDetailMapper.class);
        JudgeDetailStore store = new JudgeDetailStore(mapper, new ObjectMapper());
        TestcaseResult result = new TestcaseResult(2, "边界测试集一", "WRONG_ANSWER", 5,
                "Wrong", false, List.of("value"), List.of(Map.of("value", "2")),
                List.of("value"), List.of(Map.of("value", "1")));
        store.save(50L, List.of(result));
        ArgumentCaptor<String> encoded = ArgumentCaptor.forClass(String.class);
        verify(mapper).save(eq(50L), encoded.capture());
        when(mapper.select(50L)).thenReturn(encoded.getValue());
        assertEquals(List.of(result), store.load(50L, "WRONG_ANSWER"));
        clearInvocations(mapper);
        assertTrue(store.load(50L, "ACCEPTED").isEmpty());
        verifyNoInteractions(mapper);
        store.save(50L, List.of());
        verify(mapper).delete(50L);
    }
}
