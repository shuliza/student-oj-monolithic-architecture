#!/usr/bin/env python3
"""Serialize the reviewed inventory as a complete, three-dataset Docker seed.

No database writes. Refuses missing, stale or failed verification evidence.
By default prints SQL; ``--output`` writes a deterministic seed file.
"""
import argparse
import json
import pathlib

from build_query_bank import PROBLEM_COLUMNS, mysql_quote
from install_three_case_testcases import load_manifests, verify_manifests, verify_basic_report


def reviewed_sample(design, original):
    expected = design.get('reviewedBasicExpected')
    if not expected:
        return original
    rows = ['示例输出（经审核的基础数据结果）：', '| ' + ' | '.join(expected['columns']) + ' |',
            '| ' + ' | '.join('---' for _ in expected['columns']) + ' |']
    rows.extend('| ' + ' | '.join('NULL' if v is None else str(v) for v in row) + ' |' for row in expected['rows'])
    return '\n'.join(rows)


def build(inventory, designs):
    lines = ['-- Reviewed three-dataset bank: Run basic; Submit basic + two boundary datasets.',
             '-- For an empty Docker volume only. Existing databases use the transactional installer.',
             'SET NAMES utf8mb4;', 'USE student_oj;']
    case_id = 0
    for source in inventory['problems']:
        pid = source['id']
        design = designs[pid]
        answer = design.get('proposedAnswerSql') or source['answer_sql']
        fields = [str(pid), mysql_quote(source['title']), mysql_quote(source['description']),
                  mysql_quote(source['difficulty']), mysql_quote(source['tags']), mysql_quote(source['init_sql']),
                  mysql_quote(answer), mysql_quote(source['sample_input']),
                  mysql_quote(reviewed_sample(design, source['sample_output'])), str(source['status']),
                  'NOW()', 'NOW()', mysql_quote(source['source']), mysql_quote(source['source_id']),
                  str(source.get('source_level') or 3)]
        lines.append(f"INSERT INTO problem({PROBLEM_COLUMNS}) VALUES ({', '.join(fields)});")
        for ordinal, sql in [(1, source['init_sql']), *((c['ordinal'], c['initSql'].strip()) for c in design['cases'])]:
            case_id += 1
            lines.append('INSERT INTO problem_testcase(id, problem_id, ordinal, init_sql, created_at) VALUES '
                         f'({case_id}, {pid}, {ordinal}, {mysql_quote(sql)}, NOW());')
    lines.append('SET FOREIGN_KEY_CHECKS = 1;')
    return '\n'.join(lines) + '\n'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--inventory', type=pathlib.Path, default=pathlib.Path('staging/three-case-problems.json'))
    parser.add_argument('--manifest-dir', type=pathlib.Path, default=pathlib.Path('outputs/testcases'))
    parser.add_argument('--basic-report', type=pathlib.Path, default=pathlib.Path('outputs/testcases/basic-reference-verification.json'))
    parser.add_argument('--output', type=pathlib.Path)
    args = parser.parse_args()
    inventory = json.loads(args.inventory.read_text(encoding='utf8'))
    designs, errors = verify_manifests(load_manifests(args.manifest_dir), inventory)
    errors.extend(verify_basic_report(json.loads(args.basic_report.read_text(encoding='utf8')), designs, inventory))
    if errors:
        raise ValueError('\n'.join(errors))
    sql = build(inventory, designs)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(sql, encoding='utf-8')
    else:
        print(sql, end='')


if __name__ == '__main__':
    main()
