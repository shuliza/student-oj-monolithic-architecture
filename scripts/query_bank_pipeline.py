#!/usr/bin/env python3
"""Prepare query-only SQL questions for the Student OJ.

The input can be a JSON array or JSONL.  The script deliberately keeps the
source fields intact and adds normalized fields used by the application.  It
does not translate or rewrite SQL, which makes the staging output auditable.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path
from typing import Any, Iterable

try:
    import sqlglot
    from sqlglot import exp as sqlglot_exp
except ImportError:  # Keep the offline filter usable in a minimal Python environment.
    sqlglot = None
    sqlglot_exp = None


QUERY_KEYWORDS = {"SELECT", "WITH"}
DML_KEYWORDS = {"ALTER", "CREATE", "DELETE", "DROP", "INSERT", "REPLACE", "TRUNCATE", "UPDATE"}
DML_PROMPT_MARKERS = (
    "delete 语句",
    "update 语句",
    "insert 语句",
    "直接修改",
    "删除所有",
    "交换所有",
    "不能使用 select",
    "write a delete",
    "write an update",
    "delete statement",
    "update statement",
)


def has_select_star(sql: str) -> bool:
    """Return true for wildcard projections, including qualified stars.

    Wildcards hide the result contract from learners and make a question
    brittle when a table gains a column, so the curated bank keeps explicit
    projections only.  The expression intentionally matches stars after a
    SELECT (including SELECT DISTINCT and ``alias.*``) while leaving stars in
    arithmetic or string literals alone.
    """
    text = strip_sql_comments(sql)
    return bool(re.search(r"\bSELECT\s+(?:DISTINCT\s+)?(?:[A-Za-z_][\w$]*\.)?\*(?![\w$])", text, re.IGNORECASE))


def strip_sql_comments(sql: str) -> str:
    text = sql or ""
    output: list[str] = []
    quote = ""
    index = 0
    while index < len(text):
        char = text[index]
        if quote:
            output.append(char)
            if char == "\\" and index + 1 < len(text):
                output.append(text[index + 1])
                index += 2
                continue
            if char == quote:
                if quote in ("'", '"') and index + 1 < len(text) and text[index + 1] == quote:
                    output.append(text[index + 1])
                    index += 2
                    continue
                quote = ""
            index += 1
            continue
        if char in ("'", '"', "`"):
            quote = char
            output.append(char)
            index += 1
            continue
        if char == "#" or (char == "-" and index + 1 < len(text) and text[index + 1] == "-"):
            while index < len(text) and text[index] not in "\r\n":
                index += 1
            continue
        if char == "/" and index + 1 < len(text) and text[index + 1] == "*":
            index += 2
            while index + 1 < len(text) and text[index:index + 2] != "*/":
                index += 1
            index = min(len(text), index + 2)
            continue
        output.append(char)
        index += 1
    return "".join(output).strip()


def first_keyword(sql: str) -> str:
    """Return the first statement keyword, tolerating a wrapping parenthesis."""
    text = strip_sql_comments(sql)
    while text.startswith("("):
        text = text[1:].lstrip()
    match = re.match(r"([A-Za-z]+)", text)
    return match.group(1).upper() if match else ""


def is_query_sql(sql: str) -> bool:
    """Only SELECT/WITH statements are accepted as reference solutions."""
    return first_keyword(sql) in QUERY_KEYWORDS


def is_query_prompt(title: str, description: str) -> bool:
    text = f"{title or ''} {description or ''}".lower()
    compact = re.sub(r"\s+", "", text)
    return not any(marker in text or marker.replace(" ", "") in compact for marker in DML_PROMPT_MARKERS)


def canonical_sql(sql: str) -> str:
    text = strip_sql_comments(sql).rstrip(";")
    if sqlglot is not None:
        try:
            text = sqlglot.parse_one(text, read="mysql").sql(dialect="mysql", pretty=False)
        except Exception:
            # Keep filtering usable for a source dialect construct SQLGlot does not know.
            pass
    literals: list[str] = []

    def protect(match: re.Match[str]) -> str:
        literals.append(match.group(0))
        return f"__sql_literal_{len(literals) - 1}__"

    # Normalize keywords and whitespace without changing case-sensitive values or quoted identifiers.
    text = re.sub(r"'(?:\\.|''|[^'])*'|\"(?:\\.|\"\"|[^\"])*\"|`(?:``|[^`])*`", protect, text)
    text = re.sub(r"\s+", " ", text).strip().lower()
    for index, literal in enumerate(literals):
        text = text.replace(f"__sql_literal_{index}__", literal)
    return text


def sql_hash(sql: str) -> str:
    return hashlib.sha256(canonical_sql(sql).encode("utf-8")).hexdigest()


def classify_level(sql: str) -> int:
    """A deterministic first-pass difficulty estimate (L1-L5)."""
    text = canonical_sql(sql)
    if not is_query_sql(sql):
        return 0
    if sqlglot is not None and sqlglot_exp is not None:
        try:
            expression = sqlglot.parse_one(strip_sql_comments(sql), read="mysql")
            joins = len(list(expression.find_all(sqlglot_exp.Join)))
            groups = len(list(expression.find_all(sqlglot_exp.Group)))
            groups += len(list(expression.find_all(sqlglot_exp.Having)))
            orders = len(list(expression.find_all(sqlglot_exp.Order)))
            windows = len(list(expression.find_all(sqlglot_exp.Window)))
            subqueries = len(list(expression.find_all(sqlglot_exp.Subquery)))
            ctes = len(list(expression.find_all(sqlglot_exp.CTE)))
            if ctes or windows or subqueries >= 2 or joins >= 3:
                return 5
            if windows or subqueries or joins >= 2 or groups:
                return 4
            if joins or orders or expression.find(sqlglot_exp.Where) or expression.find(sqlglot_exp.Distinct):
                return 3
            projections = list(expression.find_all(sqlglot_exp.Select))
            if projections and all(
                    isinstance(projection, (sqlglot_exp.Star, sqlglot_exp.Column))
                    for projection in projections[0].expressions):
                return 1
            return 2
        except Exception:
            pass
    joins = len(re.findall(r"\b(?:inner|left|right|full|cross)?\s+join\b", text))
    groups = len(re.findall(r"\bgroup\s+by\b|\bhaving\b", text))
    windows = len(re.findall(r"\bover\s*\(", text))
    subqueries = max(0, text.count("select") - 1)
    ctes = 1 if text.startswith("with ") else 0
    if ctes or windows or subqueries >= 2 or joins >= 3:
        return 5
    if windows or subqueries or joins >= 2 or groups:
        return 4
    if joins or " where " in f" {text} " or " distinct " in f" {text} " or " order by " in f" {text} ":
        return 3
    if re.match(r"^select\s+(?:\*|`[^`]+`|[a-z_][\w$]*)\s+from\s+", text):
        return 1
    return 2


def display_difficulty(level: int) -> str:
    if level in (2, 3):
        return "simple"
    if level == 4:
        return "medium"
    if level == 5:
        return "hard"
    return "filtered"


def load_records(path: Path) -> Iterable[dict[str, Any]]:
    raw = path.read_text(encoding="utf-8")
    if path.suffix.lower() == ".jsonl":
        for line in raw.splitlines():
            if line.strip():
                yield json.loads(line)
        return
    data = json.loads(raw)
    if isinstance(data, dict):
        data = data.get("questions", data.get("records", []))
    if not isinstance(data, list):
        raise ValueError("input must be a JSON array/object or JSONL")
    yield from data


def prepare(records: Iterable[dict[str, Any]], min_level: int = 3) -> tuple[list[dict[str, Any]], dict[str, int]]:
    result: list[dict[str, Any]] = []
    seen: set[tuple[str, str]] = set()
    stats = {
        "input": 0,
        "filtered_non_query": 0,
        "filtered_too_easy": 0,
        "filtered_select_star": 0,
        "duplicates": 0,
        "accepted": 0,
    }
    for source in records:
        stats["input"] += 1
        sql = str(source.get("reference_sql") or source.get("answer_sql") or "").strip()
        title = str(source.get("title") or source.get("question_en") or "").strip()
        description = str(source.get("description") or source.get("question_zh") or "").strip()
        if not is_query_sql(sql) or not is_query_prompt(title, description):
            stats["filtered_non_query"] += 1
            continue
        if has_select_star(sql):
            stats["filtered_select_star"] += 1
            continue
        level = int(source.get("level") or classify_level(sql))
        if level < min_level:
            stats["filtered_too_easy"] += 1
            continue
        digest = sql_hash(sql)
        dedupe_scope = str(source.get("database") or source.get("schema") or "").strip().lower()
        dedupe_key = (dedupe_scope, digest)
        if dedupe_key in seen:
            stats["duplicates"] += 1
            continue
        seen.add(dedupe_key)
        item = dict(source)
        item.update({
            "level": level,
            "difficulty": display_difficulty(level),
            "sql_hash": digest,
            "reference_sql": sql,
            "source": source.get("source", "unknown"),
        })
        result.append(item)
    stats["accepted"] = len(result)
    return result, stats


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--min-level", type=int, default=3)
    args = parser.parse_args()
    records, stats = prepare(load_records(args.input), args.min_level)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", encoding="utf-8") as handle:
        for record in records:
            handle.write(json.dumps(record, ensure_ascii=False) + "\n")
    print(json.dumps(stats, ensure_ascii=False, sort_keys=True))


if __name__ == "__main__":
    main()
