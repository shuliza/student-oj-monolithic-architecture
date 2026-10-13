#!/usr/bin/env python3
"""Build a runnable, query-only expansion from the SpiderMan MySQL dataset.

SpiderMan stores one schema and a set of CSV tables per database.  This script
keeps the source SQL intact, converts each selected database into the sandbox's
single-database init_sql format, and verifies both the init script and every
selected reference query against the running MySQL container.

The selection is deliberately bounded and deterministic.  A small number of
representative queries from each eligible database gives the application a
substantial expansion without copying the benchmark's largest data dumps into
every single problem row.
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import re
import subprocess
import time
import urllib.error
import urllib.request
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable

from build_query_bank import _query_relationships, _sample_data_markdown
from query_bank_pipeline import canonical_sql, classify_level, is_query_prompt, is_query_sql


DEFAULT_ROOT = Path("datasets/spiderman/dataset_mysql")
DEFAULT_OUTPUT = Path("scripts/spiderman-query-expansion.json")
DEFAULT_CANDIDATES = Path("staging/spiderman_candidates.jsonl")
DEFAULT_REPORT = Path("outputs/problem-import/spiderman-scan-report.json")
DEFAULT_TRANSLATIONS = Path("scripts/spiderman-translations.json")

# Hand-reviewed titles for candidates that are intentionally kept outside the
# translation cache.  The SQL-derived fallback question remains useful because
# it states every column and condition, but a teaching bank should not expose
# mechanical labels such as "employee：筛选" to students.
FALLBACK_TITLES = {
    "spiderman-train-a3f873d9": "参与次数最多的表单",
    "spiderman-train-4a72b5f8": "选课不超过两门的学生",
    "spiderman-train-97532b7a": "选举记录最多的政党",
    "spiderman-train-eb97c1ba": "拥有多名代表的州",
    "spiderman-test-e9db747a": "多名年轻员工所在城市",
    "spiderman-train-93c0be5a": "举办多场音乐节的年份",
    "spiderman-train-ca5113be": "投资次数最多的投资人",
    "spiderman-train-d2117cdb": "平均评分最高的商品",
    "spiderman-train-227e146a": "按城市数量排序行政类型",
    "spiderman-train-2ae9a8dc": "影片数量最多的制片厂",
    "spiderman-train-c9c32f0a": "薪资高于平均值的员工",
    "spiderman-test-7b4fb76c": "起降航班最繁忙的机场",
    "spiderman-train-02ea1477": "航班数量最多的机场",
    "spiderman-train-8dd776f5": "总游戏时长最高的电子游戏",
    "spiderman-train-40e599bb": "事故记录最多的体育场",
    "spiderman-train-664860ed": "体操运动员最集中的家乡",
    "spiderman-train-62b9875a": "未获指定药物处方的患者数量",
    "spiderman-train-a7003357": "各职位的平均薪资",
    "spiderman-train-e3d9085c": "指定作者的美国机构论文",
    "spiderman-train-2f831ce6": "基础价格高于平均值的房间",
    "spiderman-train-17ef62af": "各床型房间的平均基础价格",
    "spiderman-train-78184a6b": "最近保单对应的客户",
    "spiderman-train-1f1d4872": "最常见保单类型的客户电话",
    "spiderman-train-1c16f95e": "和解记录最多的理赔",
    "spiderman-train-14039ad5": "按期刊主题排列编辑信息",
    "spiderman-train-060564aa": "信用分低于平均值的客户",
    "spiderman-train-d13cf15f": "至少参加三次活动的客户",
    "spiderman-train-3dc35267": "最常见的参与者类型",
    "spiderman-train-ccdf5b80": "各客户交叉引用的费率数量",
    "spiderman-train-b173115f": "按机器质量等级排列维修技师",
    "spiderman-train-d03ae382": "尚无制造记录的家具",
    "spiderman-train-9a038ea9": "出现次数最多的三所大学",
    "spiderman-train-4f04f032": "按酶相互作用数量排列药物",
    "spiderman-train-8b392508": "排除指定评审人的电影平均评分",
    "spiderman-test-f9f894c2": "购票最多的访客",
    "spiderman-train-91fcd1f7": "发行英文歌曲的歌手及数量",
    "spiderman-train-37c0f7e6": "各音乐节结果的出现次数",
    "spiderman-train-23c8a923": "最常见的音乐剧结果",
    "spiderman-test-80563cf7": "凯尔的朋友",
    "spiderman-train-bffa6312": "拥有低于平均年龄朋友的人",
    "spiderman-train-9746faa3": "新闻报道的记者与事件日期",
    "spiderman-test-feaebc14": "各唱片公司的管弦乐团数量",
}

# These source queries execute successfully but do not define a stable answer
# for the supplied fixture.  For example, ordering only by a tied maximum and
# then applying LIMIT 1 can return a different row between execution plans.
REJECTED_AMBIGUOUS_SOURCE_IDS = {
    "spiderman-train-c5525e47",
}
DEFAULT_CONTAINER = "wesqltest_sql-mysql-1"


@dataclass(frozen=True)
class QueryCandidate:
    split: str
    source_id: str
    database: str
    question: str
    sql: str
    level: int


@dataclass(frozen=True)
class SchemaInfo:
    tables: tuple[tuple[str, tuple[tuple[str, str], ...]], ...]
    primary_keys: tuple[tuple[str, tuple[str, ...]], ...]
    foreign_keys: tuple[tuple[str, str, str, str], ...]


def mysql_quote(value: str) -> str:
    """Quote one CSV value using MySQL's backslash string syntax."""
    text = value.replace("\\", "\\\\").replace("\0", "\\0")
    text = text.replace("\n", "\\n").replace("\r", "\\r").replace("'", "\\'")
    return f"'{text}'"


def identifier(value: str) -> str:
    return "`" + value.replace("`", "``") + "`"


def csv_value(value: str) -> str:
    """Preserve the benchmark's NULL markers while quoting all real values."""
    if value == "" or value.strip().upper() == "NULL" or value.strip() == r"\N":
        return "NULL"
    return mysql_quote(value)


def clean_schema(schema: str) -> str:
    """Remove the source database qualifier for the sandbox's generated DB."""
    # SpiderMan emits backtick-qualified identifiers for both table creation
    # and foreign-key references.  Only the database part is removed.
    cleaned = re.sub(r"`[^`]+`\.`", "`", schema)
    cleaned = re.sub(r"(?im)^\s*--.*(?:\r?\n|$)", "", cleaned)
    cleaned = re.sub(
        r"(?is)\b(?:CREATE\s+(?:DATABASE|SCHEMA)|USE)\b.*?;",
        "",
        cleaned,
    )
    return cleaned.strip()


def schema_tables(schema: str) -> list[str]:
    return re.findall(r"(?is)CREATE\s+TABLE\s+`[^`]+`\.`([^`]+)`", schema)


def parse_schema_info(schema: str) -> SchemaInfo:
    tables: list[tuple[str, tuple[tuple[str, str], ...]]] = []
    primary_keys: list[tuple[str, tuple[str, ...]]] = []
    foreign_keys: list[tuple[str, str, str, str]] = []
    table_pattern = re.compile(r"(?ims)^\s*CREATE\s+TABLE\s+(?:`[^`]+`\.)?`([^`]+)`\s*\(\s*\n(.*?)^\s*\);")
    for match in table_pattern.finditer(schema):
        table = match.group(1)
        body = match.group(2)
        columns: list[tuple[str, str]] = []
        for column_match in re.finditer(r"(?im)^\s*`([^`]+)`\s+([^,\n]+)", body):
            column_type = re.sub(r"\s+", " ", column_match.group(2).strip())
            columns.append((column_match.group(1), column_type))
        tables.append((table, tuple(columns)))
        pk = re.search(r"(?is)PRIMARY\s+KEY\s*\(([^)]+)\)", body)
        if pk:
            primary_keys.append((table, tuple(re.findall(r"`([^`]+)`", pk.group(1)))))
        for fk in re.finditer(
            r"(?is)FOREIGN\s+KEY\s*\(\s*`([^`]+)`\s*\)\s+REFERENCES\s+(?:`[^`]+`\.)?`([^`]+)`\s*\(\s*`([^`]+)`\s*\)",
            body,
        ):
            foreign_keys.append((table, fk.group(1), fk.group(2), fk.group(3)))
    return SchemaInfo(tuple(tables), tuple(primary_keys), tuple(foreign_keys))


def schema_markdown(schema: str) -> str:
    info = parse_schema_info(schema)
    primary = dict(info.primary_keys)
    foreign = {(table, column): (ref_table, ref_column) for table, column, ref_table, ref_column in info.foreign_keys}
    lines = ["表结构（字段使用 MySQL 类型，并明确标注主键 PK 与外键 FK）："]
    for table, columns in info.tables:
        lines.append(f"- `{table}`")
        for column, column_type in columns:
            markers = []
            if column in primary.get(table, ()):
                markers.append("PK")
            if (table, column) in foreign:
                ref_table, ref_column = foreign[(table, column)]
                markers.append(f"FK -> {ref_table}.{ref_column}")
            suffix = f" [{', '.join(markers)}]" if markers else ""
            lines.append(f"  - `{column}`: {column_type}{suffix}")
    return "\n".join(lines)


def build_database_init(database_dir: Path, max_insert_rows: int = 100) -> tuple[str, dict[str, Any]]:
    schema_files = sorted(database_dir.glob("*.sql"))
    if not schema_files:
        raise ValueError("database has no schema.sql")
    schema_text = "\n".join(path.read_text(encoding="utf-8") for path in schema_files)
    tables = schema_tables(schema_text)
    if not tables:
        raise ValueError("schema has no CREATE TABLE statements")

    data_dir = database_dir / "data"
    data_files = {path.stem: path for path in data_dir.glob("*.csv")}
    missing = [table for table in tables if table not in data_files]
    extra = sorted(set(data_files) - set(tables))
    if missing or extra:
        raise ValueError(f"schema/data mismatch: missing={missing}, extra={extra}")

    statements = [
        "SET NAMES utf8mb4;",
        # A few upstream CSVs contain NULL in columns declared NOT NULL.  The
        # Spider benchmark is traditionally loaded with MySQL non-strict mode,
        # which coerces those values to the column default instead of rejecting
        # the whole database.  Keep that behavior in the application sandbox.
        "SET SESSION sql_mode = '';",
        "SET FOREIGN_KEY_CHECKS = 0;",
        clean_schema(schema_text),
    ]
    row_count = 0
    insert_count = 0
    for table in tables:
        path = data_files[table]
        with path.open(encoding="utf-8-sig", newline="") as handle:
            reader = csv.reader(handle)
            try:
                columns = next(reader)
            except StopIteration:
                continue
            if not columns:
                continue
            rows: list[list[str]] = []

            def flush() -> None:
                nonlocal insert_count
                if not rows:
                    return
                column_sql = ", ".join(identifier(column) for column in columns)
                values_sql = ",\n".join(
                    "(" + ", ".join(csv_value(value) for value in row) + ")" for row in rows
                )
                statements.append(
                    f"INSERT INTO {identifier(table)} ({column_sql}) VALUES\n{values_sql};"
                )
                insert_count += 1
                rows.clear()

            for row_number, row in enumerate(reader, start=2):
                if len(row) != len(columns):
                    raise ValueError(f"{path}:{row_number}: expected {len(columns)} columns, got {len(row)}")
                rows.append(row)
                row_count += 1
                if len(rows) >= max_insert_rows:
                    flush()
            flush()
    statements.append("SET FOREIGN_KEY_CHECKS = 1;")
    return "\n\n".join(statements), {
        "database": database_dir.name,
        "tables": len(tables),
        "rows": row_count,
        "insert_statements": insert_count,
        "source_bytes": sum(path.stat().st_size for path in database_dir.rglob("*.sql"))
        + sum(path.stat().st_size for path in database_dir.rglob("*.csv")),
    }


def load_queries(root: Path) -> tuple[list[QueryCandidate], dict[str, int]]:
    result: list[QueryCandidate] = []
    seen: set[tuple[str, str]] = set()
    stats = {
        "input": 0,
        "filtered_non_query": 0,
        "filtered_too_easy": 0,
        "duplicates": 0,
        "accepted": 0,
    }
    for split in ("train", "test"):
        path = root / f"{split}_queries.csv"
        with path.open(encoding="utf-8-sig", newline="") as handle:
            for row in csv.DictReader(handle):
                stats["input"] += 1
                sql = (row.get("sql") or "").strip()
                question = (row.get("question") or "").strip()
                if not is_query_sql(sql) or not is_query_prompt(question, ""):
                    stats["filtered_non_query"] += 1
                    continue
                level = classify_level(sql)
                if level < 2:
                    stats["filtered_too_easy"] += 1
                    continue
                database = (row.get("database") or "").strip()
                key = (database.lower(), canonical_sql(sql))
                if key in seen:
                    stats["duplicates"] += 1
                    continue
                seen.add(key)
                result.append(
                    QueryCandidate(
                        split=split,
                        source_id=f"spiderman-{split}-{row.get('id', '')}",
                        database=database,
                        question=question,
                        sql=sql.rstrip(";"),
                        level=level,
                    )
                )
    stats["accepted"] = len(result)
    return result, stats


def quality_score(sql: str, level: int) -> int:
    text = sql.lower()
    score = level
    rules = (
        ("join", r"\bjoin\b", 4),
        ("group_by", r"\bgroup\s+by\b", 3),
        ("having", r"\bhaving\b", 3),
        ("window", r"\bover\s*\(", 4),
        ("cte", r"\bwith\b", 4),
        ("union", r"\bunion\b", 3),
        ("subquery", r"\bselect\b.*\bselect\b", 4),
        ("order_by", r"\border\s+by\b", 1),
        ("distinct", r"\bdistinct\b", 1),
        ("case", r"\bcase\b", 2),
    )
    for _, pattern, weight in rules:
        if re.search(pattern, text, re.IGNORECASE | re.DOTALL):
            score += weight
    score += min(3, len(re.findall(r"\bfrom\s+`?[a-zA-Z_]\w*`?", text)))
    if re.search(r"count\s*\(\s*\*\s*\)", text) and not re.search(r"group\s+by|join|having", text):
        score -= 3
    if re.search(r"\bselect\s+\*", text):
        score -= 2
    return score


def semantic_sql_key(sql: str) -> str:
    """Normalize identifier case so quoted-case variants deduplicate too."""
    normalized = canonical_sql(sql)
    return re.sub(r"`([^`]*)`", lambda match: f"`{match.group(1).lower()}`", normalized)


def fallback_translation(candidate: QueryCandidate) -> dict[str, str]:
    """Produce a specific Chinese prompt when optional translation is absent."""
    sql = re.sub(r"\s+", " ", candidate.sql.strip().rstrip(";"))
    text = sql.lower()
    tables = re.findall(r"\b(?:from|join)\s+(`[^`]+`|[a-z_][\w$]*)", sql, re.IGNORECASE)
    tables = [table.strip("`") for table in tables]
    table_text = "、".join(dict.fromkeys(tables)) or candidate.database
    def top_level_positions(phrase: str) -> list[int]:
        positions: list[int] = []
        lowered = phrase.lower()
        quote = ""
        depth = 0
        index = 0
        while index < len(sql):
            char = sql[index]
            if quote:
                if char == "\\":
                    index += 2
                    continue
                if char == quote:
                    if index + 1 < len(sql) and sql[index + 1] == quote:
                        index += 2
                        continue
                    quote = ""
                index += 1
                continue
            if char in ("'", '"', '`'):
                quote = char
                index += 1
                continue
            if char == "(":
                depth += 1
                index += 1
                continue
            if char == ")":
                depth = max(0, depth - 1)
                index += 1
                continue
            if depth == 0 and sql[index:index + len(phrase)].lower() == lowered:
                before = sql[index - 1] if index else " "
                after_index = index + len(phrase)
                after = sql[after_index] if after_index < len(sql) else " "
                if not (before.isalnum() or before == "_") and not (after.isalnum() or after == "_"):
                    positions.append(index)
            index += 1
        return positions

    select_positions = top_level_positions("select")
    from_positions = top_level_positions("from")
    projection = "题目要求的字段"
    if select_positions and from_positions:
        from_position = next((position for position in from_positions if position > select_positions[0]), None)
        if from_position is not None:
            projection = sql[select_positions[0] + len("select"):from_position].strip()
    projection = projection[:140]

    def clause(keyword: str, stops: tuple[str, ...]) -> str:
        starts = top_level_positions(keyword)
        if not starts:
            return ""
        start = starts[-1] + len(keyword)
        end = len(sql)
        for stop in stops:
            positions = [position for position in top_level_positions(stop) if position > start]
            if positions:
                end = min(end, positions[0])
        return sql[start:end].strip()

    where = clause("where", ("group by", "having", "order by", "limit", "union"))
    group = clause("group by", ("having", "order by", "limit", "union"))
    having = clause("having", ("order by", "limit", "union"))
    order = clause("order by", ("limit", "union"))
    limit_positions = top_level_positions("limit")
    limit_match = re.search(r"limit\s+(\d+)", sql[limit_positions[-1]:], re.IGNORECASE) if limit_positions else None

    operations: list[str] = []
    if re.search(r"\bjoin\b", text):
        operations.append("关联")
    if where:
        operations.append("筛选")
    if group:
        operations.append("分组统计")
    if having:
        operations.append("聚合筛选")
    if order:
        operations.append("排序")
    if limit_match:
        operations.append(f"取前{limit_match.group(1)}行")
    operation_text = "、".join(operations) or "字段查询"
    title = FALLBACK_TITLES.get(candidate.source_id, f"{table_text.split('、')[0]}：{operation_text}")
    if len(title) > 32:
        title = title[:32]

    details = [f"查询 `{table_text}`，返回 {projection}。"]
    joins = [line.removeprefix("- ") for line in _query_relationships(sql)]
    if joins:
        details.append("；".join(line.rstrip("。") for line in joins) + "。")
    if where:
        details.append(f"先按 WHERE 条件 {where} 筛选记录。")
    if group:
        details.append(f"按 {group} 分组，并在每组内计算 SELECT 中的聚合值。")
    if having:
        details.append(f"只保留满足 HAVING 条件 {having} 的分组。")
    if order:
        details.append(f"按 {order} 排序。")
    if limit_match:
        details.append(f"排序后只返回前 {limit_match.group(1)} 行。")
    return {
        "title": title,
        "question": "".join(details) + " 保持结果列顺序，不要修改数据。",
        "hint": "先确认 SELECT 返回列和 FROM/JOIN 数据来源，再按 WHERE、GROUP BY、HAVING、ORDER BY 的逻辑顺序组织查询；聚合条件放在 HAVING 或外层查询中。",
        "result_description": f"返回 {projection} 对应的字段或聚合结果，保持列顺序；如有排序和 LIMIT，按题目指定顺序输出。",
    }


def join_relationships(sql: str) -> list[str]:
    """Extract readable JOIN/ON facts for the student-facing statement.

    SpiderMan schemas do not consistently declare foreign keys, while the
    reference SQL still contains the exact relationship needed to solve the
    exercise.  Keeping the ON expression in the prompt prevents students from
    having to infer a join key from unrelated column names.
    """
    pattern = re.compile(
        r"(?is)\b(?:left|right|inner|full|cross)?\s*join\s+"
        r"(`[^`]+`|[a-zA-Z_][\w$]*)(?:\s+(?:as\s+)?(`[^`]+`|[a-zA-Z_][\w$]*))?\s+"
        r"on\s+(.*?)(?=\s+(?:left|right|inner|full|cross)?\s*join\b|\s+where\b|\s+group\s+by\b|"
        r"\s+having\b|\s+order\s+by\b|\s+limit\b|\s+union\b|\s*;?\s*$)"
    )
    relationships: list[str] = []
    for match in pattern.finditer(sql):
        table = match.group(1).strip("`")
        alias = match.group(2)
        condition = re.sub(r"\s+", " ", match.group(3).strip().rstrip(";"))
        suffix = f"（别名 `{alias.strip('`')}`）" if alias else ""
        relationships.append(f"连接 `{table}`{suffix}，连接条件：{condition}")
    return relationships


def logic_explanation(sql: str) -> list[str]:
    """Describe the query's logical execution order without giving the answer."""
    text = sql.lower()
    lines: list[str] = []
    if re.search(r"\bjoin\b", text):
        lines.append("先按 JOIN ... ON 指定的连接条件合并相关表，再进行后续筛选或统计。")
    if re.search(r"\bwhere\b", text):
        lines.append("WHERE 在分组前过滤明细行，避免无关记录进入聚合。")
    if re.search(r"\bgroup\s+by\b", text):
        lines.append("GROUP BY 将记录划分为分组；COUNT/SUM/AVG/MAX/MIN 等聚合函数分别在每个分组内计算。")
    if re.search(r"\bhaving\b", text):
        lines.append("HAVING 在聚合完成后过滤分组，不能用 WHERE 直接替代聚合条件。")
    if re.search(r"\b(select\b).*\bselect\b", text, re.IGNORECASE | re.DOTALL):
        lines.append("包含子查询时，先形成内层查询结果，再由外层查询继续筛选、连接或排序。")
    if re.search(r"\bunion\b", text):
        lines.append("UNION 合并多个查询结果，并按列位置对齐；默认会去除重复行。")
    if re.search(r"\bdistinct\b", text):
        lines.append("去重口径：DISTINCT 在返回阶段消除所有结果列都完全相同的整行，不代表分组统计。")
    if re.search(r"\border\s+by\b", text):
        lines.append("ORDER BY 在返回结果前排序；如果同时使用 LIMIT，应先明确排序字段和方向。")
    if not lines:
        lines.append("按 SELECT、FROM、WHERE 的语义组织查询，先确定数据来源，再限定返回列和记录。")
    if re.search(r"\bcount\s*\(", text):
        lines.append("口径提示：COUNT(*) 统计分组中的记录数，COUNT(字段) 不统计该字段为 NULL 的记录。")
    if re.search(r"\bavg\s*\(", text):
        lines.append("口径提示：AVG(字段) 等于分组内非 NULL 值的总和除以非 NULL 值数量。")
    if re.search(r"\b(?:in|between)\b", text):
        lines.append("范围或集合口径：IN/NOT IN 判断字段是否属于列表或子查询结果，BETWEEN 包含两个边界值。")
    if re.search(r"\b(?:coalesce|ifnull)\s*\(", text):
        lines.append("空值口径：没有匹配明细时，计算结果可能为 NULL，应按题意转换为默认值。")
    if re.search(r"\bround\s*\(", text):
        lines.append("数值口径：ROUND 在计算或聚合完成后，按题目要求保留指定小数位。")
    if re.search(r"\b(?:sum|avg)\s*\([^)]*[+*/-]", text):
        lines.append("公式口径：先对每条明细计算表达式，再对明细值进行 SUM/AVG 聚合。")
    return lines


def format_sample_output(output: str) -> str:
    """Render MySQL batch output as a readable Markdown table."""
    lines = [line.rstrip("\n") for line in str(output or "").splitlines() if line.strip()]
    if not lines:
        return ""
    rows = [line.split("\t") for line in lines]
    width = len(rows[0])
    if width == 0 or not all(len(row) == width for row in rows):
        return str(output).strip()
    header = rows[0]
    body = rows[1:]
    table = ["| " + " | ".join(header) + " |", "| " + " | ".join("---" for _ in header) + " |"]
    table.extend("| " + " | ".join(row) + " |" for row in body)
    return "\n".join(table)


def select_queries(
    candidates: Iterable[QueryCandidate],
    eligible_databases: set[str],
    per_database: int,
    max_items: int,
    min_quality_score: int,
) -> list[QueryCandidate]:
    grouped: dict[str, list[QueryCandidate]] = defaultdict(list)
    for candidate in candidates:
        if candidate.database in eligible_databases:
            grouped[candidate.database].append(candidate)

    ranked: dict[str, list[QueryCandidate]] = {}
    for database, items in grouped.items():
        ranked[database] = sorted(
            (
                item
                for item in items
                if quality_score(item.sql, item.level) >= min_quality_score
                and not re.search(r"\bselect\s+\*", item.sql, re.IGNORECASE)
                and item.source_id not in REJECTED_AMBIGUOUS_SOURCE_IDS
            ),
            key=lambda item: (-quality_score(item.sql, item.level), -item.level, item.source_id),
        )
    selected: list[QueryCandidate] = []
    selected_sql: set[str] = set()
    # First pass guarantees broad database coverage; later passes add a second
    # high-quality example without allowing a few large databases to dominate.
    for round_index in range(max(1, per_database)):
        for database in sorted(ranked):
            items = ranked[database]
            if round_index < len(items):
                candidate = items[round_index]
                normalized = canonical_sql(candidate.sql)
                if semantic_sql_key(candidate.sql) in selected_sql:
                    continue
                selected_sql.add(semantic_sql_key(candidate.sql))
                selected.append(candidate)
                if len(selected) >= max_items:
                    return selected
    return selected


def tags_for(sql: str, level: int, database: str) -> list[str]:
    text = sql.lower()
    tags = ["SPIDERMAN", f"DB:{database}", f"L{level}"]
    rules = (
        ("JOIN", r"\bjoin\b"),
        ("GROUP_BY", r"\bgroup\s+by\b"),
        ("HAVING", r"\bhaving\b"),
        ("ORDER_BY", r"\border\s+by\b"),
        ("LIMIT", r"\blimit\b"),
        ("DISTINCT", r"\bdistinct\b"),
        ("SUBQUERY", r"\bselect\b.*\bselect\b"),
        ("UNION", r"\bunion\b"),
        ("WINDOW", r"\bover\s*\("),
    )
    tags.extend(name for name, pattern in rules if re.search(pattern, text, re.IGNORECASE | re.DOTALL))
    return tags


def translate_questions(
    selected: list[QueryCandidate],
    schema_by_database: dict[str, str],
    cache_path: Path,
    batch_size: int = 2,
) -> dict[str, dict[str, str]]:
    cache: dict[str, dict[str, str]] = {}
    if cache_path.exists():
        try:
            loaded = json.loads(cache_path.read_text(encoding="utf-8"))
            cache = {str(key): value for key, value in loaded.items() if isinstance(value, dict)}
        except (OSError, json.JSONDecodeError):
            cache = {}
    missing = [item for item in selected if item.source_id not in cache]
    if missing and not os.getenv("CCTQ_TEXT_DISABLE"):
        api_key = os.getenv("CCTQ_TEXT_API_KEY")
        if not api_key:
            raise RuntimeError("missing CCTQ_TEXT_API_KEY; cannot translate SpiderMan questions")
        base_url = os.getenv("CCTQ_TEXT_BASE_URL", "https://code28.ccwu.cc/v1").rstrip("/")
        model = os.getenv("CCTQ_TEXT_MODEL", "gpt-5.5")
        for start in range(0, len(missing), batch_size):
            batch = missing[start : start + batch_size]
            payload = [
                {
                    "id": item.source_id,
                    "database": item.database,
                    "english_question": item.question,
                    "sql": item.sql,
                }
                for item in batch
            ]
            prompt = (
                "你是 SQL 课程题库编辑。请把下面题目改写成清晰、自然、简体中文的教学题面。\n"
                "必须返回 JSON 数组，每项包含 id、title、question、hint、result_description。\n"
                "title 不超过 28 个汉字；表名和字段名必须保留原样；question 要明确说明查询对象、筛选/分组/连接条件和返回结果；"
                "hint 要用中文解释解题逻辑（包括 JOIN 键、聚合口径、过滤顺序或子查询用途），不能直接给出完整答案 SQL；"
                "result_description 要说明结果列和排序要求。只能使用题目和 SQL 中出现的表、字段。\n\n"
                + json.dumps(payload, ensure_ascii=False)
            )
            request_body = json.dumps(
                {
                    "model": model,
                    "temperature": 0.1,
                    "max_tokens": 1800,
                    "messages": [{"role": "user", "content": prompt}],
                },
                ensure_ascii=False,
            ).encode("utf-8")
            request = urllib.request.Request(
                f"{base_url}/chat/completions",
                data=request_body,
                headers={
                    "Authorization": f"Bearer {api_key}",
                    "Content-Type": "application/json",
                    "User-Agent": "OpenAI-Python/1.0",
                },
                method="POST",
            )
            last_error: Exception | None = None
            for attempt in range(2):
                try:
                    with urllib.request.urlopen(request, timeout=45) as response:
                        response_json = json.loads(response.read().decode("utf-8"))
                    content = response_json["choices"][0]["message"]["content"]
                    content = re.sub(r"^```(?:json)?\s*|\s*```$", "", content.strip())
                    translated = json.loads(content)
                    for entry in translated:
                        if not isinstance(entry, dict) or not entry.get("id"):
                            continue
                        if not re.search(r"[\u4e00-\u9fff]", str(entry.get("question", ""))):
                            continue
                        cache[str(entry["id"])] = {
                            key: str(entry.get(key, "")).strip()
                            for key in ("title", "question", "hint", "result_description")
                        }
                    if all(item.source_id in cache for item in batch):
                        break
                except (OSError, urllib.error.URLError, KeyError, IndexError, json.JSONDecodeError) as exc:
                    last_error = exc
                    time.sleep(1.5 * (attempt + 1))
            if not all(item.source_id in cache for item in batch):
                # The benchmark remains usable when the optional translation
                # service is temporarily unavailable.  Keep the original
                # question in the audit trail but expose a clear Chinese
                # teaching prompt instead of leaking an English-only title.
                for item in batch:
                    cache.setdefault(item.source_id, fallback_translation(item))
            cache_path.parent.mkdir(parents=True, exist_ok=True)
            cache_path.write_text(json.dumps(cache, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    # Offline rebuilds must never reintroduce English-only or generic prompts.
    for item in selected:
        current = cache.get(item.source_id, {})
        weak = (
            not current.get("title")
            or "练习" in str(current.get("title"))
            or "相关数据，完成" in str(current.get("question"))
        )
        if weak:
            cache[item.source_id] = fallback_translation(item)
    return cache


def expansion_item(
    candidate: QueryCandidate,
    init_sql: str,
    ordinal: int,
    schema: str,
    translation: dict[str, str],
    sample_output: str,
) -> dict[str, Any]:
    title = translation.get("title") or f"查询 {candidate.database} 中的关联数据"
    question = translation.get("question") or candidate.question
    hint = translation.get("hint") or "先确认连接键，再按题目要求筛选、分组并聚合。"
    result_description = translation.get("result_description") or "返回题目要求的字段，保持参考查询的列顺序。"
    schema_text = schema_markdown(schema)
    relationships = _query_relationships(candidate.sql)
    relationship_text = (
        "\n".join(line if line.startswith("- ") else f"- {line}" for line in relationships)
        if relationships
        else "- 本题不需要跨表 JOIN。"
    )
    logic_text = "\n".join(f"- {line}" for line in logic_explanation(candidate.sql))
    sample_text = f"示例执行结果（表头 + 最多 5 行）：\n{format_sample_output(sample_output)}"
    # Show enough of the small benchmark fixture for learners to reproduce
    # the displayed reference rows instead of hiding them after four rows.
    data_sample = _sample_data_markdown(init_sql, max_rows_per_table=20)
    sample_input = schema_text
    if data_sample:
        sample_input += f"\n\n示例数据（来自本题初始化脚本，展示部分记录）：\n{data_sample}"
    return {
        "id": 10000 + ordinal,
        "title": title[:128],
        "description": (
            f"## 题目要求\n{question}\n\n"
            f"## 数据库与表结构\n数据库：`{candidate.database}`\n{schema_text}\n\n"
            f"## 本题关联关系\n{relationship_text}\n\n"
            f"## 返回结果\n{result_description}\n\n"
            f"## 解题思路提示\n{hint}\n\n"
            f"## 逻辑顺序与统计口径\n{logic_text}\n\n"
            "请只提交一条 SELECT 或 WITH 查询，不要修改数据。"
        ),
        "tags": tags_for(candidate.sql, candidate.level, candidate.database),
        "init_sql": init_sql,
        "answer_sql": candidate.sql,
        "reference_sql": candidate.sql,
        "sample_input": sample_input,
        "sample_output": sample_text,
        "level": candidate.level,
        "difficulty": {2: "simple", 3: "simple", 4: "medium", 5: "hard"}[candidate.level],
        "source": "spiderman",
        "source_id": candidate.source_id,
        "database": candidate.database,
        "source_split": candidate.split,
    }


def docker_mysql(container: str, script: str, timeout: float, capture: bool = False) -> subprocess.CompletedProcess[bytes]:
    command = [
        "docker",
        "exec",
        "-i",
        container,
        "mysql",
        "-uroot",
        "-proot",
        "--default-character-set=utf8mb4",
        "--batch",
    ]
    if not capture:
        command.append("--skip-column-names")
    return subprocess.run(
        command,
        input=script.encode("utf-8"),
        stdout=subprocess.PIPE if capture else subprocess.DEVNULL,
        stderr=subprocess.PIPE,
        timeout=timeout,
        check=False,
    )


def verify_selected(
    selected: list[QueryCandidate],
    init_by_database: dict[str, str],
    container: str,
    timeout: float,
) -> tuple[set[str], dict[str, Any]]:
    verified_databases: set[str] = set()
    failed_databases: dict[str, str] = {}
    failed_queries: dict[str, str] = {}
    sample_outputs: dict[str, str] = {}
    for database in sorted({candidate.database for candidate in selected}):
        sandbox_name = "spiderman_validate"
        init_script = (
            f"DROP DATABASE IF EXISTS `{sandbox_name}`;\n"
            f"CREATE DATABASE `{sandbox_name}` DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci;\n"
            f"USE `{sandbox_name}`;\n"
            "SET SESSION sql_mode = REPLACE(REPLACE(REPLACE(@@SESSION.sql_mode, "
            "'ONLY_FULL_GROUP_BY,', ''), ',ONLY_FULL_GROUP_BY', ''), 'ONLY_FULL_GROUP_BY', '');\n"
            + init_by_database[database]
        )
        try:
            result = docker_mysql(container, init_script, timeout)
        except (OSError, subprocess.TimeoutExpired) as exc:
            failed_databases[database] = str(exc)
            continue
        if result.returncode != 0:
            failed_databases[database] = result.stderr.decode("utf-8", errors="replace")[-2000:]
            continue

        verified_databases.add(database)
        for candidate in [item for item in selected if item.database == database]:
            try:
                result = docker_mysql(
                    container,
                    f"USE `{sandbox_name}`;\n{candidate.sql};\n",
                    timeout,
                    capture=True,
                )
            except (OSError, subprocess.TimeoutExpired) as exc:
                failed_queries[candidate.source_id] = str(exc)
                continue
            if result.returncode != 0:
                failed_queries[candidate.source_id] = result.stderr.decode("utf-8", errors="replace")[-2000:]
            else:
                rows = result.stdout.decode("utf-8", errors="replace").splitlines()[:6]
                sample_outputs[candidate.source_id] = "\n".join(rows) or "（查询结果为空）"
        try:
            docker_mysql(container, f"DROP DATABASE IF EXISTS `{sandbox_name}`;\n", timeout)
        except (OSError, subprocess.TimeoutExpired):
            pass

    report = {
        "verified_databases": len(verified_databases),
        "failed_databases": failed_databases,
        "verified_queries": sum(
            1 for candidate in selected if candidate.database in verified_databases and candidate.source_id not in failed_queries
        ),
        "failed_queries": failed_queries,
        "sample_outputs": sample_outputs,
    }
    return verified_databases, report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=DEFAULT_ROOT)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--candidates", type=Path, default=DEFAULT_CANDIDATES)
    parser.add_argument("--report", type=Path, default=DEFAULT_REPORT)
    parser.add_argument("--per-database", type=int, default=3)
    parser.add_argument("--max-items", type=int, default=240)
    parser.add_argument("--min-quality-score", type=int, default=8)
    parser.add_argument("--translation-cache", type=Path, default=DEFAULT_TRANSLATIONS)
    parser.add_argument("--max-database-bytes", type=int, default=500_000)
    parser.add_argument("--max-database-rows", type=int, default=10_000)
    parser.add_argument("--max-table-count", type=int, default=20)
    parser.add_argument("--max-insert-rows", type=int, default=100)
    parser.add_argument("--mysql-container", default=DEFAULT_CONTAINER)
    parser.add_argument("--verify-timeout", type=float, default=30.0)
    parser.add_argument("--skip-verify", action="store_true")
    args = parser.parse_args()

    all_candidates, query_stats = load_queries(args.root)
    database_stats: dict[str, dict[str, Any]] = {}
    init_by_database: dict[str, str] = {}
    skipped_databases: dict[str, str] = {}
    for database_dir in sorted((args.root / "databases").iterdir()):
        if not database_dir.is_dir():
            continue
        try:
            init_sql, stats = build_database_init(database_dir, args.max_insert_rows)
        except (OSError, ValueError) as exc:
            skipped_databases[database_dir.name] = str(exc)
            continue
        database_stats[database_dir.name] = stats
        if (
            stats["source_bytes"] <= args.max_database_bytes
            and stats["rows"] <= args.max_database_rows
            and stats["tables"] <= args.max_table_count
        ):
            init_by_database[database_dir.name] = init_sql
        else:
            skipped_databases[database_dir.name] = (
                f"limits exceeded: bytes={stats['source_bytes']}, rows={stats['rows']}, tables={stats['tables']}"
            )

    selected = select_queries(
        all_candidates,
        set(init_by_database),
        max(1, args.per_database),
        max(1, args.max_items),
        max(1, args.min_quality_score),
    )
    verification = {
        "verified_databases": len({candidate.database for candidate in selected}),
        "failed_databases": {},
        "verified_queries": len(selected),
        "failed_queries": {},
    }
    verified_databases = {candidate.database for candidate in selected}
    rejected_empty_samples: list[str] = []
    if not args.skip_verify:
        verified_databases, verification = verify_selected(
            selected, init_by_database, args.mysql_container, args.verify_timeout
        )
        selected = [candidate for candidate in selected if candidate.database in verified_databases]
        selected = [candidate for candidate in selected if candidate.source_id not in verification["failed_queries"]]
        empty_sample_ids = {
            source_id
            for source_id, output in verification.get("sample_outputs", {}).items()
            if not output.strip() or output.strip() == "（查询结果为空）"
        }
        rejected_empty_samples = sorted(empty_sample_ids)
        selected = [candidate for candidate in selected if candidate.source_id not in empty_sample_ids]

    raw_schema_by_database = {}
    for database in init_by_database:
        schema_files = sorted((args.root / "databases" / database).glob("*.sql"))
        raw_schema_by_database[database] = "\n".join(
            path.read_text(encoding="utf-8") for path in schema_files
        )
    schema_by_database = {
        database: schema_markdown(schema)
        for database, schema in raw_schema_by_database.items()
    }
    translations = translate_questions(selected, schema_by_database, args.translation_cache)
    sample_outputs = verification.get("sample_outputs", {})

    items = [
        expansion_item(
            candidate,
            init_by_database[candidate.database],
            ordinal,
            raw_schema_by_database[candidate.database],
            translations.get(candidate.source_id, {}),
            sample_outputs.get(candidate.source_id, "请先运行查询查看结果示例。"),
        )
        for ordinal, candidate in enumerate(selected, start=1)
    ]
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(items, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    args.candidates.parent.mkdir(parents=True, exist_ok=True)
    with args.candidates.open("w", encoding="utf-8") as handle:
        for candidate in all_candidates:
            handle.write(json.dumps(candidate.__dict__, ensure_ascii=False) + "\n")

    report = {
        **query_stats,
        "database_count": len(database_stats),
        "eligible_database_count": len(init_by_database),
        "skipped_databases": skipped_databases,
        "min_quality_score": args.min_quality_score,
        "selected_before_verification": len(select_queries(
            all_candidates, set(init_by_database), max(1, args.per_database), max(1, args.max_items), max(1, args.min_quality_score)
        )),
        "selected_after_verification": len(items),
        "rejected_empty_samples": rejected_empty_samples,
        "rejected_select_star": sum(
            1 for candidate in all_candidates
            if re.search(r"\bselect\s+\*", candidate.sql, re.IGNORECASE)
        ),
        "rejected_ambiguous": sorted(
            candidate.source_id
            for candidate in all_candidates
            if candidate.source_id in REJECTED_AMBIGUOUS_SOURCE_IDS
        ),
        "verification": verification,
        "output": str(args.output),
        "candidates": str(args.candidates),
    }
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
