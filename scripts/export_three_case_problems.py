#!/usr/bin/env python3
"""Export the live local problem/testcase inventory without modifying source data."""
import argparse
import collections
import datetime
import decimal
import json
import pathlib
import re
import subprocess

import pymysql


def local_connection(container):
    details = json.loads(subprocess.check_output(['docker', 'inspect', container], text=True))[0]
    environment = dict(value.split('=', 1) for value in details['Config']['Env'] if '=' in value)
    addresses = [network['IPAddress'] for network in details['NetworkSettings']['Networks'].values() if network['IPAddress']]
    return pymysql.connect(host=addresses[0], user='root', password=environment['MYSQL_ROOT_PASSWORD'],
                           charset='utf8mb4', database='student_oj',
                           cursorclass=pymysql.cursors.DictCursor, autocommit=True)


def serializable(value):
    if isinstance(value, (datetime.datetime, datetime.date, datetime.time)):
        return value.isoformat()
    if isinstance(value, decimal.Decimal):
        return str(value)
    if isinstance(value, bytes):
        return value.decode('utf8')
    raise TypeError(type(value).__name__)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--mysql-container', default='wesqltest_sql-mysql-1')
    parser.add_argument('--output', type=pathlib.Path, default=pathlib.Path('staging/three-case-problems.json'))
    args = parser.parse_args()
    connection = local_connection(args.mysql_container)
    try:
        with connection.cursor() as cursor:
            cursor.execute('SELECT * FROM problem WHERE status=1 ORDER BY id')
            problems = cursor.fetchall()
            cursor.execute('SELECT t.* FROM problem_testcase t JOIN problem p ON p.id=t.problem_id WHERE p.status=1 ORDER BY t.problem_id,t.id')
            cases = cursor.fetchall()
            grouped = collections.defaultdict(list)
            for case in cases:
                grouped[case['problem_id']].append(case)
            for problem in problems:
                problem['testcases'] = grouped[problem['id']]
    finally:
        connection.close()
    document = {'exportedAt': datetime.datetime.now(datetime.timezone.utc).isoformat(),
                'source': 'local student_oj active problem rows', 'count': len(problems), 'problems': problems}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(document, ensure_ascii=False, indent=2, default=serializable)+'\n', encoding='utf8')
    inventory = {
        'sourceCounts': dict(collections.Counter(p['source'] for p in problems)),
        'difficultyCounts': dict(collections.Counter(p['difficulty'] for p in problems)),
        'existingTestcaseCounts': dict(collections.Counter(len(p['testcases']) for p in problems)),
        'missingSqlProblemIds': [p['id'] for p in problems if not p['init_sql'].strip() or not p['answer_sql'].strip()],
        'basicInitDiffersProblemIds': [p['id'] for p in problems if len(p['testcases']) == 1 and p['testcases'][0]['init_sql'].strip() != p['init_sql'].strip()],
        'problems': [],
    }
    for problem in problems:
        tables = re.findall(r'CREATE\s+TABLE\s+(?:IF\s+NOT\s+EXISTS\s+)?`?([\w]+)', problem['init_sql'], re.I)
        features = [label for label, pattern in {
            'join': r'\bJOIN\b', 'group': r'\bGROUP\s+BY\b', 'having': r'\bHAVING\b',
            'window': r'\bOVER\s*\(', 'cte': r'^\s*WITH\b', 'distinct': r'\bDISTINCT\b',
            'limit': r'\bLIMIT\b', 'null': r'\bNULL\b', 'date': r'\b(?:DATEDIFF|DATE_ADD|DATE_SUB|TIMESTAMPDIFF|YEAR|MONTH)\s*\(',
            'round': r'\bROUND\s*\(', 'union': r'\bUNION\b', 'exists': r'\bEXISTS\b',
        }.items() if re.search(pattern, problem['answer_sql'], re.I)]
        inventory['problems'].append({'problemId': problem['id'], 'title': problem['title'], 'source': problem['source'],
                                      'difficulty': problem['difficulty'], 'tables': tables, 'answerFeatures': features,
                                      'testcaseOrdinals': [case['ordinal'] for case in problem['testcases']],
                                      'descriptionCharacters': len(problem['description']),
                                      'initSqlCharacters': len(problem['init_sql'])})
    inventory_path = args.output.with_name(args.output.stem+'-inventory.json')
    inventory_path.write_text(json.dumps(inventory, ensure_ascii=False, indent=2)+'\n', encoding='utf8')
    print(json.dumps({'count': len(problems), 'testcaseCounts': dict(collections.Counter(len(p['testcases']) for p in problems)),
                      'output': str(args.output), 'inventory': str(inventory_path)}, ensure_ascii=False))


if __name__ == '__main__':
    main()
