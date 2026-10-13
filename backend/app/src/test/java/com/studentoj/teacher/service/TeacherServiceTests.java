package com.studentoj.teacher.service;

import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;

import com.studentoj.auth.service.TokenStore;
import com.studentoj.teacher.mapper.TeacherMapper;
import java.util.List;
import java.util.Map;
import org.junit.jupiter.api.Test;

class TeacherServiceTests {
    @Test
    void disablingStudentRevokesSession() {
        TeacherMapper mapper = mock(TeacherMapper.class);
        TokenStore tokens = mock(TokenStore.class);
        when(mapper.selectStudentId(7L)).thenReturn(7L);
        TeacherService service = new TeacherService(mapper, tokens);

        service.updateStudentStatus(7L, "disabled");

        verify(mapper).updateStudentStatus(7L, "DISABLED");
        verify(tokens).revokeUser(7L);
    }

    @Test
    void resettingTeacherPasswordRevokesSession() {
        TeacherMapper mapper = mock(TeacherMapper.class);
        TokenStore tokens = mock(TokenStore.class);
        when(mapper.selectTeacherId(9L)).thenReturn(9L);
        TeacherService service = new TeacherService(mapper, tokens);

        service.resetTeacherPassword(9L, "new-password");

        verify(tokens).revokeUser(9L);
    }

    @Test
    void disabledStudentCanBeDeletedAndItsSessionIsRevoked() {
        TeacherMapper mapper = mock(TeacherMapper.class);
        TokenStore tokens = mock(TokenStore.class);
        when(mapper.selectStudentId(12L)).thenReturn(12L);
        when(mapper.deleteStudent(12L)).thenReturn(1);
        TeacherService service = new TeacherService(mapper, tokens);

        service.deleteStudent(12L);

        verify(tokens).revokeUser(12L);
        verify(mapper).deleteStudent(12L);
    }

    @Test
    void deletingGroupMovesEveryMemberToDefaultsBeforeRemovingGroup() {
        TeacherMapper mapper = mock(TeacherMapper.class);
        TokenStore tokens = mock(TokenStore.class);
        when(mapper.selectGroupById(3L)).thenReturn(3L);
        when(mapper.selectGroupMembers(3L)).thenReturn(List.of(Map.of("id", 12L), Map.of("id", 13L)));
        TeacherService service = new TeacherService(mapper, tokens);

        service.deleteGroup(3L);

        verify(mapper).removeUserFromGroup(12L);
        verify(mapper).removeUserFromGroup(13L);
        verify(mapper).deleteGroup(3L);
    }
}
