/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.baomidou.mybatisplus.core.mapper.BaseMapper
 *  org.apache.ibatis.annotations.Delete
 *  org.apache.ibatis.annotations.Insert
 *  org.apache.ibatis.annotations.Param
 *  org.apache.ibatis.annotations.Select
 */
package com.studentoj.problem.mapper;

import com.baomidou.mybatisplus.core.mapper.BaseMapper;
import com.studentoj.problem.dto.ProblemFavoritePage;
import com.studentoj.problem.entity.ProblemEntity;
import java.util.List;
import java.util.Map;
import org.apache.ibatis.annotations.Delete;
import org.apache.ibatis.annotations.Insert;
import org.apache.ibatis.annotations.Param;
import org.apache.ibatis.annotations.Select;

public interface ProblemMapper
extends BaseMapper<ProblemEntity> {
    @Select(value={"SELECT id, title, description, difficulty, tags, sample_input, sample_output, status\nFROM problem\nWHERE id = #{id} AND status = 1\n"})
    public ProblemEntity selectPublicById(@Param(value="id") Long var1);

    @Select(value={"SELECT * FROM problem WHERE id = #{id} AND status = 1"})
    public ProblemEntity selectActiveById(@Param(value="id") Long var1);

    @Select(value={"<script>\nSELECT problem_id\nFROM problem_favorite\nWHERE user_id = #{userId} AND problem_id IN\n<foreach collection='ids' item='id' open='(' separator=',' close=')'>#{id}</foreach>\n</script>\n"})
    public List<Long> selectFavoriteIds(@Param(value="userId") Long var1, @Param(value="ids") List<Long> var2);

    @Select(value={"SELECT p.id, p.title, p.difficulty\nFROM problem_favorite f\nJOIN problem p ON p.id = f.problem_id AND p.status = 1\nWHERE f.user_id = #{userId} AND f.problem_id > #{afterId}\nORDER BY f.problem_id\nLIMIT #{limit}\n"})
    public List<ProblemFavoritePage.Item> selectFavorites(@Param(value="userId") Long var1, @Param(value="afterId") long var2, @Param(value="limit") int var4);

    @Insert(value={"INSERT INTO problem_favorite (user_id, problem_id)\nSELECT #{userId}, p.id FROM problem p WHERE p.id = #{problemId} AND p.status = 1\nON DUPLICATE KEY UPDATE problem_id = problem_favorite.problem_id\n"})
    public int addFavorite(@Param(value="userId") Long var1, @Param(value="problemId") Long var2);

    @Delete(value={"DELETE FROM problem_favorite WHERE user_id = #{userId} AND problem_id = #{problemId}"})
    public void removeFavorite(@Param(value="userId") Long var1, @Param(value="problemId") Long var2);

    @Select(value={"SELECT p.id AS problem_id,\n       COUNT(DISTINCT s.user_id) AS submissions,\n       COALESCE(ROUND(COUNT(DISTINCT CASE WHEN s.status = 'ACCEPTED' THEN s.user_id END) * 100.0\n               / NULLIF(COUNT(DISTINCT s.user_id), 0)), 0) AS pass_rate\nFROM problem p\nLEFT JOIN submission s ON s.problem_id = p.id\nGROUP BY p.id\n"})
    public List<Map<String, Object>> selectStats();

    @Select(value={"<script>\nSELECT p.id AS problem_id,\n       COUNT(DISTINCT s.user_id) AS submissions,\n       COALESCE(ROUND(COUNT(DISTINCT CASE WHEN s.status = 'ACCEPTED' THEN s.user_id END) * 100.0\n               / NULLIF(COUNT(DISTINCT s.user_id), 0)), 0) AS pass_rate\nFROM problem p\nLEFT JOIN submission s ON s.problem_id = p.id\nWHERE p.id IN\n<foreach collection='ids' item='id' open='(' separator=',' close=')'>#{id}</foreach>\nGROUP BY p.id\n</script>\n"})
    public List<Map<String, Object>> selectStatsByIds(@Param(value="ids") List<Long> var1);

    @Select(value={"SELECT problem_id AS problem_id,\n       MAX(CASE WHEN status = 'ACCEPTED' THEN 2 ELSE 1 END) AS best_state\nFROM submission\nWHERE user_id = #{userId}\nGROUP BY problem_id\n"})
    public List<Map<String, Object>> selectUserState(@Param(value="userId") Long var1);

    @Select(value={"<script>\nSELECT problem_id AS problem_id,\n       MAX(CASE WHEN status = 'ACCEPTED' THEN 2 ELSE 1 END) AS best_state\nFROM submission\nWHERE user_id = #{userId}\n  AND problem_id IN\n<foreach collection='ids' item='id' open='(' separator=',' close=')'>#{id}</foreach>\nGROUP BY problem_id\n</script>\n"})
    public List<Map<String, Object>> selectUserStateByIds(@Param(value="userId") Long var1, @Param(value="ids") List<Long> var2);

    @Select(value={"SELECT difficulty, COUNT(*) AS problem_count\nFROM problem\nWHERE status = 1\nGROUP BY difficulty\n"})
    public List<Map<String, Object>> selectDifficultyCounts();

    @Select(value={"SELECT DISTINCT tags\nFROM problem\nWHERE status = 1 AND tags IS NOT NULL AND tags <> ''\nORDER BY tags\n"})
    public List<String> selectTagValues();
}

