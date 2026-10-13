"""Deterministic serialization helpers for manually curated, problem-specific cases.

Builders print manifests; callers save the resulting artifact via apply_patch.
Only CREATE statements are reused from the authoritative schema, never seed data.
"""
import datetime
import json
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[2]
PROBLEMS = {p['id']: p for p in json.loads((ROOT / 'staging/three-case-problems.json').read_text())['problems']}

def literal(value):
    if value is None:
        return 'NULL'
    if isinstance(value, (int, float)):
        return str(value)
    return "'" + str(value).replace('\\', '\\\\').replace("'", "''") + "'"

def init_sql(problem_id, tables):
    schema = re.findall(r'create\s+table\s+(?:if\s+not\s+exists\s+)?[^;]+;', PROBLEMS[problem_id]['init_sql'], re.I)
    assert schema, problem_id
    inserts = []
    for table, payload in tables.items():
        if not payload:
            continue
        # Curated builders may provide (column_spec, rows) to keep sparse
        # boundary fixtures readable; legacy builders still pass rows only.
        fields, rows = (payload if isinstance(payload, tuple) and len(payload) == 2
                        and isinstance(payload[0], str) and isinstance(payload[1], list)
                        else (None, payload))
        # Also accept the compact list-wrapped forms used by this builder:
        # [('col_a,col_b', rows)] or [('col_a', 'col_b', rows)].
        if (fields is None and isinstance(payload, list) and len(payload) == 1
                and isinstance(payload[0], tuple)):
            item = payload[0]
            if len(item) == 2 and isinstance(item[0], str) and isinstance(item[1], list):
                fields, rows = item
            elif (len(item) == 3 and isinstance(item[0], str)
                  and isinstance(item[1], str) and isinstance(item[2], list)):
                fields, rows = item[0] + ',' + item[1], item[2]
        prefix = 'INSERT INTO `' + table + '`'
        if fields:
            prefix += ' (' + ','.join('`' + f.strip() + '`' for f in fields.split(',')) + ')'
        inserts.append(prefix + ' VALUES ' + ','.join('(' + ','.join(map(literal, row)) + ')' for row in rows) + ';')
    return '\n'.join(schema + inserts)

def case(problem_id, ordinal, label, rationale, tables, columns, rows, derivation, wrong_sql=None, why_wrong=None):
    result = dict(ordinal=ordinal, label=label, rationale=rationale,
                  initSql=init_sql(problem_id, tables), expectedColumns=columns,
                  expectedRows=rows, expectedDerivation=derivation)
    if wrong_sql is not None:
        result.update(wrongSql=wrong_sql, whyWrong=why_wrong)
    return result

def problem(problem_id, review, cases, **extra):
    assert [c['ordinal'] for c in cases] == [2, 3]
    return dict(problemId=problem_id, title=PROBLEMS[problem_id]['title'], constraintsReview=review, cases=cases, **extra)

def days(first, last):
    start, end = datetime.date.fromisoformat(first), datetime.date.fromisoformat(last)
    return [((start + datetime.timedelta(days=n)).isoformat(),) for n in range((end - start).days + 1)]

def emit(entries):
    print(json.dumps(entries, ensure_ascii=False, indent=2))
