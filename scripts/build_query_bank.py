#!/usr/bin/env python3
"""Build the checked-in MySQL seed and staging manifest for the query bank.

The existing seed is treated as source material: rows that describe DML tasks
are excluded, while all accepted rows keep their original SQL and descriptions.
The expansion files are then appended with complete test cases.  Each
expansion record carries its own source and source_id so a rebuild is
idempotent across multiple datasets.
"""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Any

from query_bank_pipeline import canonical_sql, classify_level, is_query_prompt, is_query_sql, prepare

try:
    import sqlglot
    from sqlglot import exp as sqlglot_exp
except ImportError:  # Optional parser; the builder still works offline.
    sqlglot = None
    sqlglot_exp = None


PROBLEM_PREFIX = "INSERT INTO `problem`"
PROBLEM_PREFIX_PLAIN = "INSERT INTO problem("
TESTCASE_PREFIX = "INSERT INTO `problem_testcase`"
TESTCASE_PREFIX_PLAIN = "INSERT INTO problem_testcase("
PROBLEM_COLUMNS = (
    "`id`, `title`, `description`, `difficulty`, `tags`, `init_sql`, `answer_sql`, "
    "`sample_input`, `sample_output`, `status`, `created_at`, `updated_at`, "
    "`source`, `source_id`, `source_level`"
)

# Curated removals: these exercises are valid SQL, but are too close to a
# single-condition filter to justify a place in the student-facing精品题库.
# Keep the source rows intact for auditability while excluding them on every
# rebuild.
REJECTED_LOW_VALUE_SOURCE_IDS = {
    "leetcode-26",  # referee_id IS NULL OR != 2
    "leetcode-29",  # one-table area/population threshold
    "leetcode-140",  # one-table content length threshold
    "leetcode-149",  # two boolean flags on one table
}


def split_sql_values(text: str) -> list[str]:
    """Split one MySQL VALUES tuple without interpreting escaped characters."""
    values: list[str] = []
    current: list[str] = []
    quoted = False
    i = 0
    while i < len(text):
        char = text[i]
        if quoted:
            if char == "\\" and i + 1 < len(text):
                current.extend((char, text[i + 1]))
                i += 2
                continue
            if char == "'":
                if i + 1 < len(text) and text[i + 1] == "'":
                    current.extend((char, char))
                    i += 2
                    continue
                quoted = False
                i += 1
                continue
            current.append(char)
            i += 1
            continue
        if char == "'":
            quoted = True
            i += 1
            continue
        if char == ",":
            values.append("".join(current))
            current = []
        else:
            current.append(char)
        i += 1
    values.append("".join(current))
    return values


def mysql_unescape(value: str) -> str:
    replacements = {
        "0": "\0",
        "b": "\b",
        "n": "\n",
        "r": "\r",
        "t": "\t",
        "Z": "\x1a",
        "\\": "\\",
        "'": "'",
        '"': '"',
    }
    return re.sub(r"\\(.)", lambda m: replacements.get(m.group(1), m.group(1)), value.replace("''", "'"))


def mysql_quote(value: Any) -> str:
    if value is None:
        return "NULL"
    text = str(value)
    text = (
        text.replace("\\", "\\\\")
        .replace("\0", "\\0")
        .replace("\n", "\\n")
        .replace("\r", "\\r")
        .replace("'", "\\'")
    )
    return f"'{text}'"


def parse_insert_line(line: str, prefix: str) -> list[str] | None:
    if not line.startswith(prefix):
        return None
    marker = "VALUES ("
    start = line.find(marker)
    if start < 0 or not line.rstrip().endswith(");"):
        return None
    tuple_text = line[start + len(marker) : line.rstrip().rfind(");")]
    return split_sql_values(tuple_text)


def read_existing(path: Path) -> tuple[list[dict[str, Any]], list[tuple[str, list[str]]]]:
    problems: list[dict[str, Any]] = []
    testcases: list[tuple[str, list[str]]] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        fields = parse_insert_line(line, PROBLEM_PREFIX) or parse_insert_line(line, PROBLEM_PREFIX_PLAIN)
        if fields is not None:
            if len(fields) not in (12, 15):
                raise ValueError(f"unexpected problem column count: {len(fields)}")
            answer = mysql_unescape(fields[6])
            tags = [tag.strip() for tag in mysql_unescape(fields[4]).split(",") if tag.strip()]
            database_tag = next((tag[3:] for tag in tags if tag.startswith("DB:")), "")
            problems.append({
                "id": int(fields[0].strip()),
                "title": mysql_unescape(fields[1]).strip(),
                "description": mysql_unescape(fields[2]),
                "difficulty": mysql_unescape(fields[3]).strip(),
                "tags": tags,
                "init_sql": mysql_unescape(fields[5]),
                "answer_sql": answer,
                "sample_input": mysql_unescape(fields[7]),
                "sample_output": mysql_unescape(fields[8]),
                "source": mysql_unescape(fields[12]).strip() if len(fields) == 15 else "leetcode",
                "source_id": mysql_unescape(fields[13]).strip() if len(fields) == 15 else f"leetcode-{fields[0].strip()}",
                "database": database_tag,
                "raw": line,
                "level": int(fields[14].strip()) if len(fields) == 15 and fields[14].strip().isdigit() else classify_level(answer),
            })
            continue
        fields = parse_insert_line(line, TESTCASE_PREFIX) or parse_insert_line(line, TESTCASE_PREFIX_PLAIN)
        if fields is not None:
            if len(fields) != 5:
                raise ValueError(f"unexpected testcase column count: {len(fields)}")
            testcases.append((line, fields))
    return problems, testcases


def problem_line(raw: str, source: str, source_id: str, level: int) -> str:
    fields = parse_insert_line(raw, PROBLEM_PREFIX) or parse_insert_line(raw, PROBLEM_PREFIX_PLAIN)
    if fields is None or len(fields) != 12:
        raise ValueError("expected an existing problem row with 12 columns")
    values = [mysql_unescape(field).strip() if index in (0, 1, 3, 4, 9) else mysql_unescape(field)
              for index, field in enumerate(fields)]
    values[3] = {2: "EASY", 3: "EASY", 4: "MEDIUM", 5: "HARD"}.get(level, values[3])
    encoded = [
        values[0], mysql_quote(values[1]), mysql_quote(values[2]), mysql_quote(values[3]),
        mysql_quote(values[4]), mysql_quote(values[5]), mysql_quote(values[6]),
        mysql_quote(values[7]), mysql_quote(values[8]), values[9],
        mysql_quote(values[10]), mysql_quote(values[11]), mysql_quote(source),
        mysql_quote(source_id), str(level),
    ]
    return f"INSERT INTO problem({PROBLEM_COLUMNS}) VALUES ({', '.join(encoded)});"


def problem_line_from_item(item: dict[str, Any]) -> str:
    """Serialize a normalized record, including enriched legacy text."""
    level = int(item["level"])
    values = [
        int(item["id"]),
        str(item.get("title") or "").strip(),
        str(item.get("description") or ""),
        {2: "EASY", 3: "EASY", 4: "MEDIUM", 5: "HARD"}.get(level, "EASY"),
        ",".join(item.get("tags", [])),
        str(item.get("init_sql") or ""),
        str(item.get("reference_sql") or item.get("answer_sql") or ""),
        str(item.get("sample_input") or ""),
        str(item.get("sample_output") or ""),
        1,
        "NOW()",
        "NOW()",
        str(item.get("source") or "unknown"),
        str(item.get("source_id") or f"{item.get('source', 'unknown')}-{item['id']}"),
        level,
    ]
    encoded = [
        str(values[0]), mysql_quote(values[1]), mysql_quote(values[2]), mysql_quote(values[3]),
        mysql_quote(values[4]), mysql_quote(values[5]), mysql_quote(values[6]),
        mysql_quote(values[7]), mysql_quote(values[8]), str(values[9]),
        values[10], values[11], mysql_quote(values[12]), mysql_quote(values[13]), str(values[14]),
    ]
    return f"INSERT INTO problem({PROBLEM_COLUMNS}) VALUES ({', '.join(encoded)});"


def expansion_problem_line(item: dict[str, Any]) -> str:
    values = [
        item["id"],
        item["title"],
        item["description"],
        {2: "EASY", 3: "EASY", 4: "MEDIUM", 5: "HARD"}[int(item["level"])],
        ",".join(item.get("tags", [])),
        item["init_sql"],
        item["reference_sql"],
        item.get("sample_input", ""),
        item.get("sample_output", ""),
        1,
        "NOW()",
        "NOW()",
        item.get("source", "local-expansion"),
        item.get("source_id", f"local-expansion-{item['id']}"),
        int(item["level"]),
    ]
    encoded = []
    for index, value in enumerate(values):
        encoded.append(value if index in (0, 9, 10, 11, 14) and isinstance(value, (int, str)) and value in ("NOW()",) else mysql_quote(value))
    # Numeric id/status/level should remain numeric; NOW() should remain SQL.
    encoded[0] = str(values[0])
    encoded[9] = str(values[9])
    encoded[10] = values[10]
    encoded[11] = values[11]
    encoded[14] = str(values[14])
    return f"INSERT INTO problem({PROBLEM_COLUMNS}) VALUES ({', '.join(encoded)});"


def expansion_testcase_line(item: dict[str, Any]) -> str:
    # Keep generated testcase ids away from the legacy LeetCode range and
    # stable across rebuilds. Existing rows are preserved verbatim below.
    testcase_id = 1_000_000 + int(item["id"])
    return (
        "INSERT INTO problem_testcase(id, problem_id, ordinal, init_sql, created_at) VALUES "
        f"({testcase_id}, {item['id']}, 1, {mysql_quote(item['init_sql'])}, NOW());"
    )


def _schema_markdown(init_sql: str) -> str:
    """Extract a complete student-facing schema from a legacy init script."""
    tables = _parse_create_tables(init_sql)
    if not tables:
        return "- 未能从初始化脚本解析表结构，请以题目中的表格为准。"
    lines = ["字段类型按初始化脚本记录；PK 为主键，FK 为外键："]
    for table in tables:
        lines.append(f"- `{table['name']}`")
        for column in table["columns"]:
            markers: list[str] = []
            if column["name"] in table["primary"]:
                markers.append("PK")
            reference = table["foreign"].get(column["name"])
            if reference:
                markers.append(f"FK -> {reference[0]}.{reference[1]}")
            suffix = f" [{', '.join(markers)}]" if markers else ""
            lines.append(f"  - `{column['name']}`: {column['type']}{suffix}")
    return "\n".join(lines)


def _split_top_level(text: str) -> list[str]:
    parts: list[str] = []
    start = 0
    depth = 0
    quote = ""
    index = 0
    while index < len(text):
        char = text[index]
        if quote:
            if char == "\\":
                index += 2
                continue
            if char == quote:
                if index + 1 < len(text) and text[index + 1] == quote:
                    index += 2
                    continue
                quote = ""
            index += 1
            continue
        if char in ("'", '"', "`"):
            quote = char
        elif char == "(":
            depth += 1
        elif char == ")":
            depth = max(0, depth - 1)
        elif char == "," and depth == 0:
            parts.append(text[start:index].strip())
            start = index + 1
        index += 1
    tail = text[start:].strip()
    if tail:
        parts.append(tail)
    return parts


def _identifier_list(text: str) -> list[str]:
    return [item.strip().strip("`").strip() for item in _split_top_level(text) if item.strip()]


def _parse_create_tables(init_sql: str) -> list[dict[str, Any]]:
    """Parse CREATE TABLE definitions while handling nested type parentheses."""
    header = re.compile(
        r"(?is)\bCREATE\s+TABLE\s+(?:IF\s+NOT\s+EXISTS\s+)?(`[^`]+`|[A-Za-z_]\w*)\s*\("
    )
    tables: list[dict[str, Any]] = []
    for match in header.finditer(init_sql or ""):
        open_index = match.end() - 1
        depth = 0
        quote = ""
        close_index = None
        index = open_index
        while index < len(init_sql):
            char = init_sql[index]
            if quote:
                if char == "\\":
                    index += 2
                    continue
                if char == quote:
                    if index + 1 < len(init_sql) and init_sql[index + 1] == quote:
                        index += 2
                        continue
                    quote = ""
                index += 1
                continue
            if char in ("'", '"', "`"):
                quote = char
            elif char == "(":
                depth += 1
            elif char == ")":
                depth -= 1
                if depth == 0:
                    close_index = index
                    break
            index += 1
        if close_index is None:
            continue
        table_name = match.group(1).strip("`")
        body = init_sql[open_index + 1:close_index]
        columns: list[dict[str, str]] = []
        primary: set[str] = set()
        foreign: dict[str, tuple[str, str]] = {}
        for chunk in _split_top_level(body):
            normalized = chunk.strip()
            primary_match = re.match(r"(?is)^PRIMARY\s+KEY\s*\((.*)\)", normalized)
            if primary_match:
                primary.update(_identifier_list(primary_match.group(1)))
                continue
            foreign_match = re.search(
                r"(?is)FOREIGN\s+KEY\s*\(([^)]+)\)\s+REFERENCES\s+(`[^`]+`|[A-Za-z_]\w*)\s*\(([^)]+)\)",
                normalized,
            )
            if foreign_match:
                local_columns = _identifier_list(foreign_match.group(1))
                ref_table = foreign_match.group(2).strip("`")
                ref_columns = _identifier_list(foreign_match.group(3))
                for local, remote in zip(local_columns, ref_columns):
                    foreign[local] = (ref_table, remote)
                continue
            column_match = re.match(r"(?is)^(`[^`]+`|[A-Za-z_]\w*)\s+(.+)$", normalized)
            if not column_match:
                continue
            column_name = column_match.group(1).strip("`")
            remainder = column_match.group(2).strip()
            type_match = re.match(
                r"(?is)^([A-Za-z]+(?:\s+(?:UNSIGNED|SIGNED|ZEROFILL|BINARY))?\s*(?:\([^)]*\))?)",
                remainder,
            )
            data_type = re.sub(r"\s+", " ", type_match.group(1).strip()).upper() if type_match else "UNKNOWN"
            columns.append({"name": column_name, "type": data_type})
            if re.search(r"(?i)\bPRIMARY\s+KEY\b", remainder):
                primary.add(column_name)
            inline_reference = re.search(
                r"(?is)\bREFERENCES\s+(`[^`]+`|[A-Za-z_]\w*)\s*\(\s*(`[^`]+`|[A-Za-z_]\w*)\s*\)",
                remainder,
            )
            if inline_reference:
                foreign[column_name] = (
                    inline_reference.group(1).strip("`"),
                    inline_reference.group(2).strip("`"),
                )
        tables.append({"name": table_name, "columns": columns, "primary": primary, "foreign": foreign})
    return tables


def _split_sql_statements(sql: str) -> list[str]:
    statements: list[str] = []
    start = 0
    quote = ""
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
        if char in ("'", '"', "`"):
            quote = char
        elif char == ";":
            statement = sql[start:index].strip()
            if statement:
                statements.append(statement)
            start = index + 1
        index += 1
    tail = sql[start:].strip()
    if tail:
        statements.append(tail)
    return statements


def _display_sql_value(value: str) -> str:
    value = value.strip()
    if len(value) >= 2 and value[0] in ("'", '"') and value[-1] == value[0]:
        value = mysql_unescape(value[1:-1])
    return value.replace("|", "\\|")


def _sample_data_markdown(init_sql: str, max_rows_per_table: int = 4) -> str:
    """Render a small, readable data sample from INSERT statements."""
    schema_columns = {
        table["name"]: [column["name"] for column in table["columns"]]
        for table in _parse_create_tables(init_sql or "")
    }
    tables: dict[str, dict[str, Any]] = {}
    pattern = re.compile(
        r"(?is)^INSERT\s+INTO\s+((?:`[^`]+`\s*\.\s*)?`[^`]+`|[A-Za-z_]\w*)"
        r"\s*(?:\((.*?)\))?\s+VALUES\s+(.+)$"
    )
    for statement in _split_sql_statements(init_sql or ""):
        match = pattern.match(statement.strip())
        if not match:
            continue
        table_name = match.group(1).split(".")[-1].strip().strip("`")
        columns = _identifier_list(match.group(2)) if match.group(2) else []
        entry = tables.setdefault(table_name, {"columns": schema_columns.get(table_name, columns), "rows": []})
        if columns and not entry["columns"]:
            entry["columns"] = columns
        for tuple_text in _split_top_level(match.group(3)):
            tuple_text = tuple_text.strip()
            if not (tuple_text.startswith("(") and tuple_text.endswith(")")):
                continue
            if len(entry["rows"]) >= max_rows_per_table:
                break
            entry["rows"].append([_display_sql_value(value) for value in _split_top_level(tuple_text[1:-1])])
    lines: list[str] = []
    for table_name, entry in tables.items():
        if not entry["rows"]:
            continue
        columns = entry["columns"]
        lines.append(f"表 `{table_name}` 示例数据：")
        if columns and all(len(row) == len(columns) for row in entry["rows"]):
            lines.append("| " + " | ".join(f"`{column}`" for column in columns) + " |")
            lines.append("| " + " | ".join("---" for _ in columns) + " |")
            lines.extend("| " + " | ".join(row) + " |" for row in entry["rows"])
        else:
            lines.extend("| " + " | ".join(row) + " |" for row in entry["rows"])
    return "\n".join(lines)


def _result_columns(sql: str) -> list[str]:
    """Return readable output labels from the outer SELECT."""
    if sqlglot is not None and sqlglot_exp is not None:
        try:
            expression = sqlglot.parse_one(sql, read="mysql")
            select = expression.find(sqlglot_exp.Select)
            if select is not None:
                labels = [str(projection.alias_or_name or projection.sql(dialect="mysql")).strip("`")
                          for projection in select.expressions]
                if labels:
                    return labels
        except Exception:
            pass
    match = re.search(r"(?is)\bselect\s+(.*?)\s+from\b", sql or "")
    if not match:
        return []
    return [item.strip().strip("`") for item in _split_top_level(match.group(1))]


def _format_local_sample_output(item: dict[str, Any]) -> str:
    """Add explicit result columns to compact local expansion samples."""
    raw = str(item.get("sample_output") or "").strip()
    if not raw or "示例输出" in raw:
        return raw
    columns = _result_columns(str(item.get("answer_sql") or item.get("reference_sql") or ""))
    if not columns:
        return f"示例输出（参考结果）：\n{raw}"
    rows = [line.strip() for line in raw.splitlines() if line.strip()]
    values = [[part.strip() for part in line.split("|")] for line in rows]
    if not values or not all(len(parts) == len(columns) for parts in values):
        return f"示例输出（参考结果；列顺序：{'、'.join(f'`{column}`' for column in columns)}）：\n{raw}"
    return (f"示例输出（参考结果）：\n| {' | '.join(f'`{column}`' for column in columns)} |\n"
            f"| {' | '.join('---' for _ in columns)} |\n" +
            "\n".join("| " + " | ".join(parts) + " |" for parts in values))


def _ensure_sample_input(item: dict[str, Any]) -> str:
    current = str(item.get("sample_input") or "").strip()
    if "示例数据" in current or ("示例输入" in current and "|" in current):
        return current
    # Local expansion examples are intentionally small, so show enough rows
    # for every returned value to be checked against the reference output.
    data = _sample_data_markdown(str(item.get("init_sql") or ""), max_rows_per_table=10)
    if not data:
        return current
    return f"{current}\n\n示例数据（来自初始化脚本，展示部分记录）：\n{data}" if current else data


def _join_relationships(sql: str) -> list[str]:
    cte_names = {
        match.group(1).strip("`").lower()
        for match in re.finditer(r"(?is)(?:\bwith\s+|,\s*)(`[^`]+`|[A-Za-z_]\w*)\s+as\s*\(", sql or "")
    }
    pattern = re.compile(
        r"(?is)\b(?:left|right|inner|full|cross)?\s*join\s+"
        r"(`[^`]+`|[A-Za-z_]\w*)(?:\s+(?:as\s+)?(`[^`]+`|[A-Za-z_]\w*))?\s+"
        r"on\s+(.*?)(?=\s+(?:left|right|inner|full|cross)?\s*join\b|\s+using\b|\s+where\b|\s+group\s+by\b|\s+having\b|\s+order\s+by\b|\s+limit\b|\s+union\b|\s*;?\s*$)"
    )
    using_pattern = re.compile(
        r"(?is)\b(?:left|right|inner|full|cross)?\s*join\s+"
        r"(`[^`]+`|[A-Za-z_]\w*)(?:\s+(?:as\s+)?(`[^`]+`|[A-Za-z_]\w*))?\s+"
        r"using\s*\(([^)]+)\)"
    )
    bare_pattern = re.compile(
        r"(?is)\b(?:left|right|inner|full|cross)?\s*join\s+"
        r"(`[^`]+`|[A-Za-z_]\w*)(?:\s+(?:as\s+)?(`[^`]+`|[A-Za-z_]\w*))?"
        r"(?=\s+(?:where|group\s+by|having|order\s+by|limit|union)\b|\s*;?\s*$)"
    )
    result: list[str] = []
    for match in pattern.finditer(sql):
        table = match.group(1).strip("`")
        alias = match.group(2)
        condition = re.sub(r"\s+", " ", match.group(3).strip().rstrip(";"))
        alias_text = f"（别名 `{alias.strip('`')}`）" if alias else ""
        label = "中间结果" if table.lower() in cte_names else ""
        result.append(f"- 连接{label} `{table}`{alias_text}，连接条件：{condition}")
    for match in using_pattern.finditer(sql):
        table = match.group(1).strip("`")
        alias = match.group(2)
        columns = ", ".join(f"`{column.strip().strip('`')}`" for column in match.group(3).split(","))
        alias_text = f"（别名 `{alias.strip('`')}`）" if alias else ""
        label = "中间结果" if table.lower() in cte_names else ""
        result.append(f"- 连接{label} `{table}`{alias_text}，连接条件：USING ({columns})，两侧使用同名字段匹配。")
    for match in bare_pattern.finditer(sql):
        table = match.group(1).strip("`")
        alias = match.group(2)
        alias_text = f"（别名 `{alias.strip('`')}`）" if alias else ""
        label = "中间结果" if table.lower() in cte_names else ""
        result.append(f"- 连接{label} `{table}`{alias_text}，连接条件：未写 ON/USING，表示先生成两表笛卡尔积，再由 WHERE 条件筛选。")
    return result


def _query_relationships(sql: str) -> list[str]:
    """Describe explicit joins plus relationships expressed by subqueries."""
    result = _join_relationships(sql)
    text = sql or ""
    lower = text.lower()
    if sqlglot is not None and sqlglot_exp is not None:
        try:
            expression = sqlglot.parse_one(text, read="mysql")
            ctes = {cte.alias_or_name.lower() for cte in expression.find_all(sqlglot_exp.CTE)}
            tables = list(dict.fromkeys(
                table.name for table in expression.find_all(sqlglot_exp.Table)
                if table.name and table.name.lower() not in ctes
            ))
        except Exception:
            tables = list(dict.fromkeys(
                match.group(1).strip("`")
                for match in re.finditer(r"(?is)\b(?:from|join)\s+(`[^`]+`|[A-Za-z_]\w*)", text)
            ))
    else:
        tables = list(dict.fromkeys(
            match.group(1).strip("`")
            for match in re.finditer(r"(?is)\b(?:from|join)\s+(`[^`]+`|[A-Za-z_]\w*)", text)
        ))

    subquery_tables = list(dict.fromkeys(
        match.group(1).strip("`")
        for match in re.finditer(
            r"(?is)\(\s*select\b.*?\bfrom\s+(`[^`]+`|[A-Za-z_]\w*)", text
        )
    ))
    in_matches = re.findall(
        r"(?is)(`?[A-Za-z_]\w*`?(?:\.`?[A-Za-z_]\w*`?)?)\s+"
        r"((?:NOT\s+)?IN)\s*\(\s*SELECT\s+(.+?)\s+FROM\s+(`[^`]+`|[A-Za-z_]\w*)",
        text,
    )
    for outer_expr, operator, inner_expr, table in in_matches:
        result.append(
            f"- 通过 {operator.upper()} 子查询关联外层表达式 `{outer_expr}` 与 `{table.strip('`')}` 的查询列 "
            f"`{inner_expr.strip()}`，用于判断是否存在匹配值。"
        )
    if re.search(r"\b(?:NOT\s+)?EXISTS\b", lower):
        for table in subquery_tables:
            result.append(
                f"- 使用 EXISTS/NOT EXISTS 检查外层记录在子查询表 `{table}` 中是否有匹配行，"
                "只保留满足存在性条件的外层记录。"
            )
    if subquery_tables and not in_matches and not re.search(r"\b(?:NOT\s+)?EXISTS\b", lower):
        for table in subquery_tables:
            result.append(f"- 外层查询先从子查询表 `{table}` 计算中间值，再用于外层筛选或比较。")
    if len(tables) >= 2 and not result and not subquery_tables:
        joined = "、".join(f"`{table}`" for table in tables)
        result.append(f"- FROM 同时使用 {joined}；先生成组合行，再按 WHERE 条件限定两侧字段的匹配关系。")
    if re.search(r"\bunion\b", lower):
        result.append("- UNION 将多个查询分支按列位置合并；UNION 默认会去除重复结果。")
    return list(dict.fromkeys(result))


def _legacy_logic(sql: str) -> list[str]:
    text = sql.lower()
    lines: list[str] = []
    if re.search(r"\bjoin\b", text):
        lines.append("先按 JOIN ... ON 的连接条件合并表，再进行筛选或统计。")
    if re.search(r"\bwhere\b", text):
        lines.append("WHERE 在分组前过滤明细行。")
    if re.search(r"\bgroup\s+by\b", text):
        lines.append("GROUP BY 划分分组；COUNT/SUM/AVG/MAX/MIN 在每个分组内计算。")
    if re.search(r"\bhaving\b", text):
        lines.append("HAVING 在聚合完成后过滤分组。")
    if re.search(r"\bselect\b.*\bselect\b", text, re.I | re.S):
        lines.append("子查询先形成内层结果，再由外层查询继续筛选或汇总。")
    if re.search(r"\bunion\b", text):
        lines.append("UNION 按列位置合并多个查询分支，UNION 默认会去除重复行。")
    if re.search(r"\bover\s*\(", text):
        lines.append("窗口函数先按分区键划分数据，再按排序键计算，不会把明细行合并成一行。")
    if re.search(r"\border\s+by\b", text):
        lines.append("ORDER BY 决定最终展示顺序；与 LIMIT 联用时先排序再截取。")
    if not lines:
        lines.append("先确定数据来源和返回列，再按题目条件筛选记录。")
    if re.search(r"\bcount\s*\(", text):
        lines.append("统计口径：COUNT(*) 统计记录数，COUNT(字段) 不统计该字段为 NULL 的记录。")
    if re.search(r"\bavg\s*\(", text):
        lines.append("统计口径：AVG 只对非 NULL 值求平均。")
    if re.search(r"\bdate_format\s*\(|\byear\s*\(", text):
        lines.append("时间口径：先将日期转换为题目要求的月份或年份，再按该时间粒度分组。")
    if re.search(r"\bcase\b|sum\s*\([^)]*=", text):
        lines.append("条件统计口径：每条记录只在满足对应条件时计入该列，其他状态计为 0。")
    if re.search(r"\b(?:lag|lead|row_number|dense_rank)\s*\(", text):
        lines.append("窗口计算口径：先按 PARTITION BY 划分分区，再按 ORDER BY 排序；排名是否并列由窗口函数决定。")
    if re.search(r"\bdistinct\b", text):
        lines.append("去重口径：DISTINCT 在返回阶段消除完全相同的整行，不能替代分组统计。")
    if re.search(r"\bexists\b|\bnot\s+exists\b", text):
        lines.append("存在性判断：EXISTS/NOT EXISTS 只判断子查询是否有匹配行，不会复制子查询的多行结果。")
    if re.search(r"\b(?:in|between)\b", text):
        lines.append("范围或集合条件：IN/NOT IN 判断字段是否属于列表或子查询结果，BETWEEN 包含两个边界值。")
    if re.search(r"\bcoalesce\s*\(|ifnull\s*\(", text):
        lines.append("空值口径：没有匹配明细时聚合结果可能为 NULL，应按题意转换为默认值。")
    if re.search(r"\bround\s*\(", text):
        lines.append("数值口径：ROUND 在计算或聚合完成后按题目要求保留指定小数位。")
    if re.search(r"\b(?:sum|avg)\s*\([^)]*[+*/-]", text):
        lines.append("公式口径：先对每条明细计算表达式，再对明细值进行 SUM/AVG 聚合。")
    # Make the arithmetic visible to students instead of leaving the meaning
    # implicit in a compact reference query.  These notes are deliberately
    # phrased as calculation rules, so they remain correct when aliases change.
    if re.search(r"\bavg\s*\([^)]*/", text):
        lines.append("公式提示：先逐行计算“分子 ÷ 分母”，再对这些比值求平均；分母为 0 的记录需按题目规则处理。")
    elif re.search(r"\bavg\s*\(", text):
        lines.append("公式提示：平均值 = 所有非 NULL 明细值之和 ÷ 非 NULL 明细值数量。")
    if re.search(r"\bsum\s*\([^)]*\)\s*/\s*(?:count|sum)\s*\(", text):
        lines.append("公式提示：比例 = 满足条件的记录数（或金额） ÷ 总记录数；需要百分比时再乘以 100。")
    elif re.search(r"\bcount\s*\([^)]*\)[\s\S]*?/\s*count\s*\(", text):
        lines.append("公式提示：转化率/占比 = 满足条件的记录数 ÷ 总记录数；若题目使用百分比口径，先乘以 100 再比较阈值。")
    elif re.search(r"\bsum\s*\(", text) and re.search(r"\b(?:if|case)\b", text):
        lines.append("公式提示：条件满足时计入对应值，否则计为 0，再对每组求和。")
    elif re.search(r"\bsum\s*\(", text):
        lines.append("公式提示：按题目要求的分组粒度，对每条明细值求和。")
    if re.search(r"\b(?:datediff|timestampdiff|timediff)\s*\(", text):
        lines.append("公式提示：时间差的单位由函数参数决定；先确认起止时间方向，再进行汇总或比较。")
    if re.search(r"\b(?:least|greatest)\s*\([^)]*\)", text) and re.search(r"-", text):
        lines.append("公式提示：先取边界值中的较小/较大者，再与当前值相减，确保结果含义与题目一致。")
    return lines


def _normalize_markdown_table_boundaries(text: str) -> str:
    """Terminate GFM tables before following prose in imported descriptions."""
    lines = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    pipe = re.compile(r"^\s*\|.*\|\s*$")
    separator = re.compile(r"^\s*\|(?:\s*:?-{3,}:?\s*\|)+\s*$")
    output: list[str] = []
    fenced = False
    index = 0
    while index < len(lines):
        line = lines[index]
        if re.match(r"^\s*```", line):
            fenced = not fenced
            output.append(line)
            index += 1
            continue
        starts_table = not fenced and bool(pipe.match(line)) and bool(separator.match(lines[index + 1] if index + 1 < len(lines) else ""))
        if not starts_table:
            output.append(line)
            index += 1
            continue
        if output and output[-1].strip():
            output.append("")
        while index < len(lines) and pipe.match(lines[index]):
            output.append(lines[index])
            index += 1
        if index < len(lines) and lines[index].strip():
            output.append("")
    return "\n".join(output)


def _legacy_hint(sql: str) -> str:
    text = sql.lower()
    steps: list[str] = []
    if re.search(r"\bjoin\b", text):
        steps.append("先按照关联条件连接主表和明细表，确认连接不会丢失题目要求保留的主表记录。")
    if re.search(r"\bwhere\b", text):
        steps.append("再在 WHERE 中筛选明细记录；涉及聚合结果的条件应放在 HAVING 或外层查询。")
    if re.search(r"\bgroup\s+by\b", text):
        steps.append("明确分组粒度后再计算聚合值，并检查 COUNT(*) 与 COUNT(字段) 对 NULL 的差异。")
    if re.search(r"\b(?:over|lag|lead|row_number|dense_rank)\b", text):
        steps.append("窗口函数保留明细行，先确定分区键和排序键，再决定并列排名或累计范围。")
    if re.search(r"\b(?:with|exists)\b", text):
        steps.append("先单独验证子查询或 CTE 的中间结果，再将它用于外层筛选或连接。")
    if re.search(r"\bunion\b", text):
        steps.append("分别完成 UNION 的每个查询分支，确认列数和列含义一致后再合并结果。")
    if re.search(r"\bdistinct\b", text):
        steps.append("需要去重时使用 DISTINCT，并确认去重范围是完整结果行而不是单个字段。")
    if re.search(r"\b(?:round|date_format|year|month|datediff|date_add|date_sub)\s*\(", text):
        steps.append("先按题目指定的时间或数值精度转换，再进行筛选、分组或排序。")
    if re.search(r"\border\s+by\b", text):
        steps.append("最后按题目指定的字段排序；若有 LIMIT，排序后再截取。")
    return "".join(steps) or "先确定数据来源和返回列，再按题目条件筛选记录。"


def _replace_legacy_logic(description: str, sql: str) -> str:
    """Refresh the logic section for rows enriched by an earlier build."""
    marker = "## 逻辑顺序与统计口径"
    if marker not in description:
        return description
    before, rest = description.split(marker, 1)
    tail_match = re.search(r"\n\n请只提交一条 SELECT 或 WITH 查询，不要修改数据。\s*$", rest)
    tail = tail_match.group(0) if tail_match else "\n\n请只提交一条 SELECT 或 WITH 查询，不要修改数据。"
    return (
        f"{before}{marker}\n" +
        "\n".join(f"- {line}" for line in _legacy_logic(sql)) +
        tail
    )


def _replace_legacy_hint(description: str, sql: str) -> str:
    """Refresh the generic hint in rows enriched by an earlier build."""
    marker = "## 解题思路提示"
    next_marker = "\n\n## 逻辑顺序与统计口径"
    if marker not in description or next_marker not in description:
        return description
    before, rest = description.split(marker, 1)
    _, after = rest.split(next_marker, 1)
    return f"{before}{marker}\n{_legacy_hint(sql)}{next_marker}{after}"


def _apply_curated_corrections(item: dict[str, Any]) -> dict[str, Any]:
    """Apply reviewed semantic fixes to legacy exercises before serialization."""
    item = dict(item)
    problem_id = int(item.get("id") or 0)
    sql = str(item.get("answer_sql") or item.get("reference_sql") or "")

    if problem_id == 123:
        sql = sql.replace("PARTITION BY Products.product_name", "PARTITION BY Products.product_id")
    elif problem_id in (134, 135):
        if "ORDER BY Calendar.month" not in sql:
            sql = sql.rstrip() + "\nORDER BY Calendar.month"
    elif problem_id == 136:
        if "ORDER BY MONTH" not in sql:
            sql = sql.rstrip() + "\nORDER BY MONTH"
    elif problem_id == 143:
        if "ORDER BY user_id" not in sql:
            sql = sql.rstrip() + "\nORDER BY user_id"
    elif problem_id in (179, 180):
        sql = sql.replace("accumulated_salary < 70000", "accumulated_salary <= 70000")
        sql = sql.replace("Juniors.accumulated_salary < (", "Juniors.accumulated_salary <= (")
    elif problem_id == 181:
        sql = re.sub(
            r"FROM Subscriptions\s+LEFT JOIN Streams\s+USING \(account_id\)\s+WHERE\s+2021 BETWEEN YEAR\(Subscriptions\.start_date\) AND YEAR\(Subscriptions\.end_date\)\s+AND YEAR\(Streams\.stream_date\) != 2021",
            "FROM Subscriptions\nWHERE\n  2021 BETWEEN YEAR(Subscriptions.start_date) AND YEAR(Subscriptions.end_date)\n  AND NOT EXISTS (\n    SELECT 1\n    FROM Streams\n    WHERE Streams.account_id = Subscriptions.account_id\n      AND YEAR(Streams.stream_date) = 2021\n  )",
            sql,
            flags=re.I,
        )
    elif problem_id == 184:
        sql = sql.replace(
            "COUNT(Purchases.visit_id) / COUNT(Visits.visit_id)",
            "COUNT(Purchases.visit_id) * 100.0 / COUNT(Visits.visit_id)",
        )
        sql = sql.replace(
            "COUNT(Purchases.visit_id) * 100.0 / COUNT(Visits.visit_id) >= 0.8",
            "COUNT(Purchases.visit_id) * 100.0 / COUNT(Visits.visit_id) >= 80",
        )
        sql = sql.replace(
            "COUNT(Purchases.visit_id) * 100.0 / COUNT(Visits.visit_id) >= 0.5",
            "COUNT(Purchases.visit_id) * 100.0 / COUNT(Visits.visit_id) >= 50",
        )
        description = str(item.get("description") or "")
        item["description"] = description.replace(
            "转化率=(100 * 1)/ 1 = 1。他获得了钻石奖。",
            "转化率=(100 * 1)/ 1 = 100。他获得了钻石奖。",
        )
    elif problem_id == 193:
        sql = sql.replace("ROW_NUMBER() OVER() AS `row_number`", "ROW_NUMBER() OVER(ORDER BY first_col) AS `row_number`", 1)
        sql = sql.replace("ROW_NUMBER() OVER() AS `row_number`", "ROW_NUMBER() OVER(ORDER BY second_col DESC) AS `row_number`", 1)
    elif problem_id == 201:
        description = str(item.get("description") or "")
        item["description"] = description.replace(
            "表中最多有 30 个不同的商店 store。",
            "本系统的可执行测试用例固定使用 `LC_Store`、`Nozama`、`Shop`、`Souq` 四个商店列；请按这四个列名完成透视。",
        ).replace("实现 PivotProducts 过程来重新组织 Products 表", "编写一条查询来重新组织 Products 表").replace(
            "过程应该在重新组织表之后返回它。", "查询应返回重组后的结果。"
        )
    elif problem_id == 202:
        description = str(item.get("description") or "")
        item["description"] = description.replace(
            "不同测试用例的商店名称可能会不同。至少有1家店，最多30家店。",
            "本系统的可执行测试用例固定使用 `LC_Store`、`Nozama`、`Shop`、`Souq` 四个商店列；请按这四个列名完成逆透视。",
        ).replace("实现 UnpivotProducts 过程来重新组织 Products 表", "编写一条查询来重新组织 Products 表").replace(
            "过程应该在重新组织表之后返回它。", "查询应返回重组后的结果。"
        )
    elif problem_id == 208:
        sql = sql.replace("ORDER BY spending DESC", "ORDER BY spending DESC, user_id ASC")
    elif problem_id == 237:
        sql = sql.replace("INNER JOIN Orders", "LEFT JOIN Orders")
        sql = sql.replace("INNER JOIN Items", "LEFT JOIN Items")
        sql = sql.replace(
            "COUNT(DISTINCT Orders.item_id) AS num_items",
            "COUNT(DISTINCT CASE WHEN Items.item_brand <> Users.favorite_brand THEN Orders.item_id END) AS num_items",
        )
        sql = re.sub(r"\s+WHERE Items\.item_brand != Users\.favorite_brand", "", sql)
        if "ORDER BY seller_id" not in sql:
            sql = sql.rstrip() + "\nORDER BY seller_id"

    item["answer_sql"] = sql
    if "reference_sql" in item:
        item["reference_sql"] = sql
    return item


def enrich_legacy_problem(item: dict[str, Any]) -> dict[str, Any]:
    """Normalize older rows into the same Chinese teaching layout as expansions."""
    item = _apply_curated_corrections(item)
    if item.get("source") == "spiderman":
        item = dict(item)
        item["sample_input"] = _ensure_sample_input(item)
        return item
    if "## 数据库与表结构" in str(item.get("description", "")):
        # Already enriched rows still receive deterministic relationship fixes
        # when the teaching extractor gains support for another JOIN form.
        item = dict(item)
        description = _normalize_markdown_table_boundaries(str(item.get("description") or ""))
        item["description"] = description
        relationships = _query_relationships(str(item.get("answer_sql") or ""))
        if relationships and "## 本题关联关系" in description and "## 返回结果" in description:
            relation_text = "\n".join(relationships)
            before, rest = description.split("## 本题关联关系", 1)
            _, after = rest.split("## 返回结果", 1)
            item["description"] = f"{before}## 本题关联关系\n{relation_text}\n\n## 返回结果{after}"
        item["description"] = _replace_legacy_logic(
            item["description"], str(item.get("answer_sql") or "")
        )
        item["description"] = _replace_legacy_hint(
            item["description"], str(item.get("answer_sql") or "")
        )
        item["sample_input"] = _ensure_sample_input(item)
        return item
    original = _normalize_markdown_table_boundaries(str(item.get("description") or "").strip())
    replacements = (
        (r"\bColumn Name\b", "列名"),
        (r"\bType\b", "类型"),
        (r"\bInput\s*:", "输入："),
        (r"\bOutput\s*:", "输出："),
        (r"\bExample\s*\d*\s*:", "示例："),
        (r"\bExplanation\s*:", "解释："),
        (r"\bTable\s*:", "表："),
        (r"\btable\b", "表"),
        (r"\bEmployee table\b", "Employee 表"),
        (r"\bResult\s*:", "结果："),
    )
    for source, target in replacements:
        original = re.sub(source, target, original, flags=re.IGNORECASE)
    schema = _schema_markdown(str(item.get("init_sql") or ""))
    relationships = _query_relationships(str(item.get("answer_sql") or ""))
    relation_text = "\n".join(relationships) if relationships else "- 本题不需要跨表 JOIN。"
    sample_output = str(item.get("sample_output") or "").strip()
    input_text = str(item.get("sample_input") or "").strip()
    item = dict(item)
    item["description"] = (
        f"## 题目要求\n{original}\n\n"
        f"## 数据库与表结构\n{schema}\n\n"
        f"## 本题关联关系\n{relation_text}\n\n"
        "## 返回结果\n示例输出中的列名就是需要返回的结果列；除题目明确要求外，不要额外返回字段。\n\n"
        f"## 解题思路提示\n{_legacy_hint(str(item.get('answer_sql') or ''))}\n\n"
        f"## 逻辑顺序与统计口径\n" + "\n".join(f"- {line}" for line in _legacy_logic(str(item.get("answer_sql") or ""))) + "\n\n"
        "请只提交一条 SELECT 或 WITH 查询，不要修改数据。"
    )
    item["sample_input"] = (
        f"{schema}\n\n示例输入（表头与数据）：\n{input_text}"
        if input_text else schema
    )
    item["sample_input"] = _ensure_sample_input(item)
    item["sample_output"] = _format_local_sample_output(item) if sample_output else "请根据题目要求返回结果。"
    return item


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=Path, default=Path("deploy/mysql/02-problems.sql"))
    parser.add_argument(
        "--expansion",
        type=Path,
        action="append",
        default=None,
        help="Expansion JSON file; repeat to include multiple sources.",
    )
    parser.add_argument("--output", type=Path, default=Path("deploy/mysql/02-problems.sql"))
    parser.add_argument("--staging", type=Path, default=Path("staging/query_questions.jsonl"))
    parser.add_argument("--report", type=Path, default=Path("outputs/problem-import/query-bank-report.json"))
    parser.add_argument(
        "--min-level",
        type=int,
        default=3,
        help="Minimum internal difficulty level to keep (default: L3).",
    )
    args = parser.parse_args()

    existing_all, existing_testcases = read_existing(args.seed)
    expansion_paths = args.expansion or [
        Path("scripts/query-bank-expansion.json"),
        Path("scripts/spiderman-query-expansion.json"),
    ]
    expansion: list[dict[str, Any]] = []
    for expansion_path in expansion_paths:
        if not expansion_path.exists():
            continue
        records = json.loads(expansion_path.read_text(encoding="utf-8"))
        if not isinstance(records, list):
            raise ValueError(f"expansion file must contain a JSON array: {expansion_path}")
        expansion.extend(records)
    # Expansion files are authoritative snapshots for their source.  Discard
    # previously generated rows from those sources before appending the new
    # snapshot, otherwise a changed selection rule would accumulate stale rows.
    managed_sources = {str(item.get("source") or "local-expansion") for item in expansion}
    existing = [item for item in existing_all if item["source"] not in managed_sources]
    existing_source_ids = {item["source_id"] for item in existing}
    expansion_records = []
    for item in expansion:
        source = str(item.get("source") or "local-expansion")
        source_id = str(item.get("source_id") or f"{source}-{item['id']}")
        if source_id in existing_source_ids:
            continue
        expansion_records.append({
            **item,
            "source": source,
            "source_id": source_id,
            "reference_sql": item.get("reference_sql") or item["answer_sql"],
        })
    # Normalize every non-SpiderMan record before filtering and serialization.
    # This keeps the checked-in seed, staging manifest, API and editor aligned.
    existing = [enrich_legacy_problem(item) for item in existing]
    expansion_records = [enrich_legacy_problem(item) for item in expansion_records]
    source_records = [
        item for item in (existing + expansion_records)
        if str(item.get("source_id") or "") not in REJECTED_LOW_VALUE_SOURCE_IDS
    ]
    id_owners: dict[int, tuple[str, str]] = {}
    for item in source_records:
        item_id = int(item["id"])
        owner = (str(item["source"]), str(item["source_id"]))
        if item_id in id_owners and id_owners[item_id] != owner:
            raise ValueError(f"duplicate problem id {item_id}: {id_owners[item_id]} and {owner}")
        id_owners[item_id] = owner
    accepted, stats = prepare(source_records, min_level=args.min_level)
    lines = [
        "-- ---------------------------------------------------------------------------",
        f"-- Student OJ query-only SQL bank: {len(accepted)} problems + test cases",
        "-- Sources: existing LeetCode seed (DML prompts removed), local expansion, and SpiderMan.",
        "-- Generated by scripts/build_query_bank.py; do not edit rows by hand.",
        "-- ---------------------------------------------------------------------------",
        "USE student_oj;",
        "SET NAMES utf8mb4;",
        "SET FOREIGN_KEY_CHECKS = 0;",
        "SET @has_problem_source := (SELECT COUNT(*) FROM information_schema.columns WHERE table_schema = DATABASE() AND table_name = 'problem' AND column_name = 'source');",
        "SET @problem_source_ddl := IF(@has_problem_source = 0, 'ALTER TABLE problem ADD COLUMN source VARCHAR(64) NOT NULL DEFAULT ''builtin''', 'SELECT 1');",
        "PREPARE problem_source_stmt FROM @problem_source_ddl;",
        "EXECUTE problem_source_stmt;",
        "DEALLOCATE PREPARE problem_source_stmt;",
        "SET @has_problem_source_id := (SELECT COUNT(*) FROM information_schema.columns WHERE table_schema = DATABASE() AND table_name = 'problem' AND column_name = 'source_id');",
        "SET @problem_source_id_ddl := IF(@has_problem_source_id = 0, 'ALTER TABLE problem ADD COLUMN source_id VARCHAR(128) NULL', 'SELECT 1');",
        "PREPARE problem_source_id_stmt FROM @problem_source_id_ddl;",
        "EXECUTE problem_source_id_stmt;",
        "DEALLOCATE PREPARE problem_source_id_stmt;",
        "SET @has_problem_source_level := (SELECT COUNT(*) FROM information_schema.columns WHERE table_schema = DATABASE() AND table_name = 'problem' AND column_name = 'source_level');",
        "SET @problem_source_level_ddl := IF(@has_problem_source_level = 0, 'ALTER TABLE problem ADD COLUMN source_level TINYINT NULL', 'SELECT 1');",
        "PREPARE problem_source_level_stmt FROM @problem_source_level_ddl;",
        "EXECUTE problem_source_level_stmt;",
        "DEALLOCATE PREPARE problem_source_level_stmt;",
        "ALTER TABLE problem MODIFY COLUMN init_sql LONGTEXT;",
        "ALTER TABLE problem MODIFY COLUMN answer_sql LONGTEXT;",
        "ALTER TABLE problem_testcase MODIFY COLUMN init_sql LONGTEXT;",
        "DELETE FROM problem_testcase;",
        "DELETE FROM problem;",
        "",
    ]
    for item in accepted:
        lines.append(problem_line_from_item(item))
    lines.extend(["", "-- Query test cases", ""])
    accepted_leetcode_ids = {int(item["id"]) for item in accepted if item["source"] == "leetcode"}
    for raw, fields in existing_testcases:
        if int(fields[1].strip()) in accepted_leetcode_ids:
            lines.append(raw)
    for item in accepted:
        if item["source"] != "leetcode":
            lines.append(expansion_testcase_line(item))
    lines.extend(["", "SET FOREIGN_KEY_CHECKS = 1;", ""])
    args.output.write_text("\n".join(lines), encoding="utf-8")

    args.staging.parent.mkdir(parents=True, exist_ok=True)
    with args.staging.open("w", encoding="utf-8") as handle:
        for item in accepted:
            handle.write(json.dumps(item, ensure_ascii=False) + "\n")

    report = {
        **stats,
        "rejected_low_value": sorted(
            source_id
            for source_id in REJECTED_LOW_VALUE_SOURCE_IDS
            if any(str(item.get("source_id") or "") == source_id for item in existing_all + expansion)
        ),
        "existing_input": len(existing_all),
        "existing_after_source_replacement": len(existing),
        "expansion_input": len(expansion),
        "expansion_files": [str(path) for path in expansion_paths if path.exists()],
        "expansion_sources": {
            source: sum(1 for item in expansion if str(item.get("source") or "local-expansion") == source)
            for source in sorted({str(item.get("source") or "local-expansion") for item in expansion})
        },
        "output_problems": len(accepted),
        "output_testcases": sum(1 for line in lines if line.startswith(TESTCASE_PREFIX)) + sum(
            1 for line in lines if line.startswith("INSERT INTO problem_testcase")
        ),
        "removed_titles": [
            item["title"] for item in existing
            if item["source"] == "leetcode" and int(item["id"]) not in accepted_leetcode_ids
        ],
        "output": str(args.output),
        "staging": str(args.staging),
    }
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
