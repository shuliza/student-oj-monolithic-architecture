#!/usr/bin/env python3
"""Verify all installed questions through the running local Java judge.

Uses teacher preview with null submissionId/userId, so no student submissions,
grades or activity are created. Each preview uses the real sandbox and all
three installed cases. Authentication headers are read without being printed.
"""
import argparse
import concurrent.futures
import json
import pathlib
import subprocess
import urllib.request

from export_three_case_problems import local_connection
from install_three_case_testcases import load_manifests


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--app-container', default='wesqltest_sql-app-1')
    parser.add_argument('--mysql-container', default='wesqltest_sql-mysql-1')
    parser.add_argument('--output', type=pathlib.Path,
                        default=pathlib.Path('outputs/testcases/installed-bank-http-verification.json'))
    args = parser.parse_args()
    details = json.loads(subprocess.check_output(['docker', 'inspect', args.app_container], text=True))[0]
    env = dict(v.split('=', 1) for v in details['Config']['Env'] if '=' in v)
    binding = details['NetworkSettings']['Ports']['8080/tcp'][0]
    if binding['HostIp'] != '127.0.0.1' or env.get('MYSQL_DATABASE') != 'student_oj':
        raise RuntimeError('Verifier requires the explicitly local application binding and database')
    base = 'http://127.0.0.1:' + binding['HostPort']
    designs = {d['problemId']: d for _, rows in load_manifests(pathlib.Path('outputs/testcases')) for d in rows}
    inventory = {p['id']: p for p in json.loads(pathlib.Path('staging/three-case-problems.json').read_text())['problems']}
    connection = local_connection(args.mysql_container)
    try:
        with connection.cursor() as cursor:
            cursor.execute('SELECT id, description, answer_sql, init_sql FROM problem WHERE status=1 ORDER BY id')
            problems = cursor.fetchall()
            cursor.execute('SELECT problem_id, ordinal, init_sql FROM problem_testcase ORDER BY problem_id, ordinal')
            cases = cursor.fetchall()
    finally:
        connection.close()
    installed = {}
    for case in cases:
        installed.setdefault(case['problem_id'], []).append(case)
    if {p['id'] for p in problems} != set(inventory) or set(designs) != set(inventory):
        raise RuntimeError('Installed, designed and exported question IDs must match exactly')
    for p in problems:
        d, source = designs[p['id']], inventory[p['id']]
        expected = [source['init_sql'].strip(), *(c['initSql'].strip() for c in d['cases'])]
        actual = installed[p['id']]
        if ([c['ordinal'] for c in actual] != [1, 2, 3]
                or [c['init_sql'].strip() for c in actual] != expected
                or p['init_sql'].strip() != expected[0]
                or p['answer_sql'] != (d.get('proposedAnswerSql') or source['answer_sql'])
                or p['description'] != source['description']):
            raise RuntimeError(f"Installed content differs from reviewed content: {p['id']}")

    def judge(pid, sql):
        request = urllib.request.Request(base + '/api/judge/run', method='POST',
            headers={'Content-Type': 'application/json',
                     'X-Internal-Auth': env['STUDENTOJ_AUTH_INTERNAL_SECRET'],
                     'X-Auth-User-Id': '910001', 'X-Auth-User-Role': 'TEACHER',
                     'X-Auth-Username': 'local-bank-verifier'},
            data=json.dumps({'submissionId': None, 'userId': None, 'problemId': pid,
                             'sqlContent': sql}).encode())
        with urllib.request.urlopen(request, timeout=60) as response:
            return json.load(response)

    def verify(p):
        pid = p['id']
        record = {'problemId': pid, 'passed': False, 'probes': []}
        try:
            success = judge(pid, p['answer_sql'])
            record['referenceStatus'] = success['status']
            if success['status'] != 'ACCEPTED' or success['caseResults'] or success['message'] != '提交正确':
                record['error'] = 'Reference must pass three cases and expose no case details'
                record['result'] = success
                return record
            for case in designs[pid]['cases']:
                result = judge(pid, case['wrongSql'])
                outcomes = result.get('caseResults', [])
                probe = {'ordinal': case['ordinal'], 'status': result['status'],
                         'caseStatuses': [c['status'] for c in outcomes]}
                record['probes'].append(probe)
                if ([c['ordinal'] for c in outcomes] != [1, 2, 3]
                        or result['status'] != 'WRONG_ANSWER'
                        or outcomes[case['ordinal'] - 1]['status'] != 'WRONG_ANSWER'
                        or any(c['status'] not in {'ACCEPTED', 'WRONG_ANSWER'} for c in outcomes)):
                    record['error'] = 'Executable logic-error probe must fail its intended case with all three outcomes'
                    record['result'] = result
                    return record
                if any(not c['expectedColumns'] for c in outcomes):
                    record['error'] = 'Failure must retain reference output columns for all three cases'
                    return record
            record['passed'] = True
        except Exception as error:
            record['error'] = str(error).replace(env['STUDENTOJ_AUTH_INTERNAL_SECRET'], '<REDACTED>')
        return record

    records = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
        futures = [pool.submit(verify, p) for p in problems]
        for future in concurrent.futures.as_completed(futures):
            records.append(future.result())
            if len(records) % 32 == 0:
                print(f'Verified {len(records)}/{len(problems)} questions; failures={sum(not r["passed"] for r in records)}', flush=True)
    records.sort(key=lambda r: r['problemId'])
    failures = [r for r in records if not r['passed']]
    report = {'scope': 'All installed questions; live local Java teacher preview, no submission persistence',
              'problemCount': len(problems), 'datasetCount': len(problems) * 3,
              'logicProbeCount': sum(len(r['probes']) for r in records),
              'status': 'passed' if not failures else 'failed', 'records': records, 'failures': failures}
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps({k: report[k] for k in ['problemCount', 'datasetCount', 'logicProbeCount', 'status']}))
    if failures:
        print('Failed problem IDs:', [r['problemId'] for r in failures])
    return 1 if failures else 0


if __name__ == '__main__':
    raise SystemExit(main())
