# MySQL 初始化脚本

MySQL 容器首次启动时，会按文件名顺序执行挂载到 `/docker-entrypoint-initdb.d/` 下的 `.sql` 文件。脚本只会在数据卷为空时执行。

| 执行顺序 | 容器内文件名 | 源文件 | 作用 |
| --- | --- | --- | --- |
| 1 | `01-init.sql` | `init.sql` | 建库建表、沙箱库与账号、班级/用户/示例题等基础种子 |
| 2 | `02-problems.sql` | `02-problems.sql` | 512 道仅查询题与对应测试用例 |

`02-problems.sql` 会先清理 `problem` 与 `problem_testcase`，再导入完整题库数据。当前题库包含 256 道 LeetCode 查询题、23 道本地扩展题和 233 道精选 SpiderMan 查询题，共 512 行，仅保留内部难度 L3-L5；要求 `DELETE`/`UPDATE` 的题目不会进入学生题库。SpiderMan 题目携带完整的字段类型、主外键关系、CSV 数据初始化脚本和真实执行样例，并已用 MySQL 容器逐题验证。每道题都有 `source`、`source_id` 和 `source_level`，便于追溯与后续增量导入。

重新初始化：

```bash
docker compose down -v
docker compose up -d --build
```

## 重新生成 02-problems.sql

题库由可重复执行的流水线生成。流水线会先按参考 SQL 的首个语句和题面语义过滤非查询题，再计算内部 L2-L5 难度、做规范化 SQL 去重，并把扩展题的 staging 数据写入 `staging/query_questions.jsonl`：

```bash
python3 scripts/build_query_bank.py
```

本地扩展题维护在 `scripts/query-bank-expansion.json`；SpiderMan 扩展由 `scripts/build_spiderman_expansion.py` 从 `datasets/spiderman/dataset_mysql` 构建。该脚本默认每个合格数据库最多选 3 道高质量题、总量最多 240 道，过滤过于简单的单表查询，并用运行中的 MySQL 容器验证初始化、参考查询和样例输出；当前正式种子经验证写入 233 道 SpiderMan 题。题面翻译缓存位于 `scripts/spiderman-translations.json`，外部翻译服务不可用时会使用可审计的中文教学模板。PGExercises 保留为 PostgreSQL 候选源，未在未翻译/未验证前写入 MySQL 正式题库。不要直接覆盖正式 SQL 种子。

流水线在环境中安装了 SQLGlot 时优先使用 MySQL AST 做规范化和难度分析；未安装时会自动回退到内置的 SQL 词法规则。可选安装：`python3 -m pip install sqlglot`。

如果运行中的数据库里更新了题目，可以用 `mysqldump` 重新导出：

```bash
{
  cat <<'HEADER'
-- ---------------------------------------------------------------------------
-- Student OJ 题库种子：SQL 题目 + 测试用例
-- ---------------------------------------------------------------------------
USE student_oj;

SET NAMES utf8mb4;
SET FOREIGN_KEY_CHECKS = 0;

DELETE FROM problem_testcase;
DELETE FROM problem;

HEADER
  docker exec student-oj-mysql-1 mysqldump -uroot -proot \
    --default-character-set=utf8mb4 \
    --no-create-info --complete-insert --skip-extended-insert \
    --skip-comments --single-transaction \
    student_oj problem problem_testcase
  printf '\nSET FOREIGN_KEY_CHECKS = 1;\n'
} > deploy/mysql/02-problems.sql
```
