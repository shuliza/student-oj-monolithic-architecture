#!/usr/bin/env python3
"""Validate the complete, student-facing SQL bank."""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path
from typing import Any

from build_query_bank import read_existing
from query_bank_pipeline import canonical_sql, has_select_star, is_query_sql

try:
    import sqlglot
    from sqlglot import exp as sqlglot_exp
except ImportError:  # pragma: no cover - normal builds install SQLGlot.
    sqlglot = None
    sqlglot_exp = None


REQUIRED_SECTIONS = (
    "## 题目要求",
    "## 数据库与表结构",
    "## 本题关联关系",
    "## 返回结果",
    "## 解题思路提示",
    "## 逻辑顺序与统计口径",
)
GENERIC_MARKERS = (
    "综合查询练习",
    "请根据题目要求返回结果",
    "未能从初始化脚本解析表结构",
    "查询结果为空",
    "相关数据，完成",
    "练习",
)
STRUCTURAL_ENGLISH = re.compile(
    r"(?im)^\s*(?:column\s+name|type|input|output|example|explanation|table|result)\s*:"
)


def _schema_tables(item: dict[str, Any]) -> set[str]:
    text = f"{item.get('description', '')}\n{item.get('sample_input', '')}"
    return {match.group(1).strip().lower() for match in re.finditer(r"^\s*-\s*`([^`]+)`\s*$", text, re.M)}


def _referenced_tables(sql: str) -> tuple[set[str], str | None]:
    """Return physical table names and a parse error, excluding CTE names."""
    if sqlglot is None or sqlglot_exp is None:
        names = {
            match.group(1).strip("`").lower()
            for match in re.finditer(r"(?is)\b(?:from|join)\s+(`[^`]+`|[A-Za-z_]\w*)", sql)
        }
        return names, None
    try:
        expression = sqlglot.parse_one(sql, read="mysql")
    except Exception as exc:  # pragma: no cover - diagnostic for new rows.
        return set(), str(exc)
    ctes = {cte.alias_or_name.lower() for cte in expression.find_all(sqlglot_exp.CTE)}
    names = {
        table.name.lower()
        for table in expression.find_all(sqlglot_exp.Table)
        if table.name and table.name.lower() not in ctes
    }
    return names, None


def _has_english_sentence(text: str) -> bool:
    """Detect wholly English prose while ignoring data/code lines."""
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line or re.search(r"[\u4e00-\u9fff]", line):
            continue
        if "|" in line or "`" in line or line.startswith(("#", "-", "+")):
            continue
        if re.match(r"^\d+\s*[:：]", line) or "=" in line:
            continue
        words = re.findall(r"[A-Za-z]+", line)
        if len(words) >= 7 and re.search(r"[.!?]$", line):
            return True
    return False


def _relation_section(description: str) -> str:
    if "## 本题关联关系" not in description:
        return ""
    return description.split("## 本题关联关系", 1)[1].split("## 返回结果", 1)[0]


def _scope(item: dict[str, Any]) -> str:
    tables = ",".join(sorted(_schema_tables(item)))
    return f"{item.get('source', '')}:{item.get('database', '')}:{tables}"


def validate(path: Path) -> tuple[list[dict[str, Any]], list[str]]:
    problems, testcases = read_existing(path)
    errors: list[str] = []
    seen_sql: dict[tuple[str, str], str] = {}
    testcase_counts = Counter(int(fields[1].strip()) for _, fields in testcases)
    for item in problems:
        item_id = str(item["id"])
        title = str(item.get("title") or "").strip()
        description = str(item.get("description") or "")
        init_sql = str(item.get("init_sql") or "").strip()
        answer_sql = str(item.get("answer_sql") or "").strip()
        sample_input = str(item.get("sample_input") or "").strip()
        sample_output = str(item.get("sample_output") or "").strip()
        if not title:
            errors.append(f"{item_id}: empty title")
        if not description:
            errors.append(f"{item_id}: empty description")
        if not init_sql:
            errors.append(f"{item_id}: empty init SQL")
        if not answer_sql:
            errors.append(f"{item_id}: empty reference SQL")
        if not sample_input:
            errors.append(f"{item_id}: empty sample input")
        if not sample_output:
            errors.append(f"{item_id}: empty sample output")
        if int(item.get("level") or 0) < 3:
            errors.append(f"{item_id}: level is below L3")
        if not is_query_sql(answer_sql):
            errors.append(f"{item_id}: reference SQL is not SELECT/WITH")
        if has_select_star(answer_sql):
            errors.append(f"{item_id}: wildcard SELECT * is not allowed")
        missing_sections = [section for section in REQUIRED_SECTIONS if section not in description]
        if missing_sections:
            errors.append(f"{item_id}: missing sections {', '.join(missing_sections)}")
        if not re.search(r"[\u4e00-\u9fff]", title + description):
            errors.append(f"{item_id}: no Chinese teaching text")
        if not re.search(r"[\u4e00-\u9fff]", title):
            errors.append(f"{item_id}: title is not translated to Chinese")
        if STRUCTURAL_ENGLISH.search(description):
            errors.append(f"{item_id}: untranslated English structural label")
        if _has_english_sentence(description):
            errors.append(f"{item_id}: untranslated English sentence")
        combined = "\n".join((title, description, sample_input, sample_output))
        for marker in GENERIC_MARKERS:
            if re.search(marker, combined, re.IGNORECASE):
                errors.append(f"{item_id}: generic/fallback text: {marker}")
        if "（查询结果为空）" in sample_output:
            errors.append(f"{item_id}: empty result marker")
        if "示例数据" not in sample_input and not ("示例输入" in sample_input and "|" in sample_input):
            errors.append(f"{item_id}: sample input does not include concrete example rows")
        if not re.search(r"示例(?:输出|执行结果)", sample_output):
            errors.append(f"{item_id}: sample output lacks a labeled result example")
        if re.search(r"\b(?:OVER|LAG|LEAD|ROW_NUMBER|DENSE_RANK)\s*\(", answer_sql, re.IGNORECASE):
            logic = description.split("## 逻辑顺序与统计口径", 1)[-1]
            if "窗口" not in logic or not ("排序" in logic or "ORDER BY" in logic):
                errors.append(f"{item_id}: window query lacks partition/order explanation")
        if re.search(r"\b(?:EXISTS|NOT\s+EXISTS)\b", answer_sql, re.IGNORECASE):
            logic = description.split("## 逻辑顺序与统计口径", 1)[-1]
            if "存在性" not in logic:
                errors.append(f"{item_id}: EXISTS query lacks existence semantics")
        if re.search(r"\b(?:COALESCE|IFNULL)\s*\(", answer_sql, re.IGNORECASE):
            logic = description.split("## 逻辑顺序与统计口径", 1)[-1]
            if "空值" not in logic:
                errors.append(f"{item_id}: NULL fallback lacks explanation")
        if testcase_counts[item["id"]] != 3:
            errors.append(f"{item_id}: expected exactly three testcases, got {testcase_counts[item['id']]}")
        cases = [fields for _, fields in testcases if int(fields[1].strip()) == item['id']]
        if sorted(int(fields[2].strip()) for fields in cases) != [1, 2, 3]:
            errors.append(f'{item_id}: testcase ordinals must be exactly 1,2,3')

        normalized = canonical_sql(answer_sql)
        duplicate_key = (_scope(item), normalized)
        if duplicate_key in seen_sql:
            errors.append(f"{item_id}: duplicate semantic SQL with {seen_sql[duplicate_key]}")
        else:
            seen_sql[duplicate_key] = item_id

        schema = _schema_tables(item)
        referenced, parse_error = _referenced_tables(answer_sql)
        if parse_error:
            errors.append(f"{item_id}: SQL parse error: {parse_error}")
        missing_tables = sorted(table for table in referenced if table not in schema)
        if missing_tables:
            errors.append(f"{item_id}: tables missing from presented schema: {', '.join(missing_tables)}")
        if re.search(r"\bJOIN\b", answer_sql, re.IGNORECASE):
            relation = _relation_section(description)
            if "连接条件" not in relation:
                errors.append(f"{item_id}: JOIN lacks an explicit relation section")
            if not re.search(r"\b(?:ON|USING)\b", answer_sql, re.IGNORECASE) and "笛卡尔积" not in relation:
                errors.append(f"{item_id}: JOIN without ON/USING is not explained")
        referenced_count = len(referenced)
        if referenced_count >= 2 and re.search(r"\(\s*SELECT\b", answer_sql, re.IGNORECASE):
            relation = _relation_section(description)
            if not any(marker in relation for marker in ("子查询", "中间值", "存在性")):
                errors.append(f"{item_id}: multi-table subquery relationship is not explained")
        if re.search(r"\bUNION\b", answer_sql, re.IGNORECASE):
            logic = description.split("## 逻辑顺序与统计口径", 1)[-1]
            if "UNION" not in logic or not any(marker in logic for marker in ("去除重复", "保留重复", "重复行")):
                errors.append(f"{item_id}: UNION query lacks column/deduplication semantics")
        if re.search(r"\bDISTINCT\b", answer_sql, re.IGNORECASE):
            logic = description.split("## 逻辑顺序与统计口径", 1)[-1]
            if "去重" not in logic:
                errors.append(f"{item_id}: DISTINCT query lacks deduplication semantics")
        if re.search(r"\bROUND\s*\(", answer_sql, re.IGNORECASE):
            logic = description.split("## 逻辑顺序与统计口径", 1)[-1]
            if "数值口径" not in logic and "四舍五入" not in logic:
                errors.append(f"{item_id}: ROUND query lacks precision explanation")

    expected_ids = {item["id"] for item in problems}
    for problem_id in sorted(problem_id for problem_id in testcase_counts if problem_id not in expected_ids):
        errors.append(f"{problem_id}: testcase has no corresponding problem")
    return problems, errors


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", type=Path, nargs="?", default=Path("deploy/mysql/02-problems.sql"))
    args = parser.parse_args()
    problems, errors = validate(args.path)
    if errors:
        print(json.dumps({"records": len(problems), "errors": errors}, ensure_ascii=False, indent=2))
        return 1
    print(json.dumps({"records": len(problems), "unique_sql": len(problems), "status": "ok"}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
