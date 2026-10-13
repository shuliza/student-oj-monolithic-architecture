#!/usr/bin/env python3
"""Validate and atomically install the curated three-case problem bank.

The default mode is read-only. ``--install`` is deliberately explicit and is
intended for the local database only after every manifest has passed its
disposable-MySQL verification. The basic dataset is copied from the live
problem row, never from a hand-designed manifest.
"""
import argparse
import datetime
import hashlib
import json
import pathlib

from export_three_case_problems import local_connection, serializable
from three_case_manifest_evidence import fingerprint, source_fingerprint, case_fingerprint


def digest(value):
    return hashlib.sha256(value.encode('utf-8')).hexdigest()


def reviewed_sample(design):
    expected = design['reviewedBasicExpected']
    lines = ['示例输出（经审核的基础数据结果）：',
             '| ' + ' | '.join(expected['columns']) + ' |',
             '| ' + ' | '.join('---' for _ in expected['columns']) + ' |']
    lines.extend('| ' + ' | '.join('NULL' if v is None else str(v) for v in row) + ' |'
                 for row in expected['rows'])
    return '\n'.join(lines)


def load_manifests(root):
    manifests = []
    for path in sorted(root.glob('designed-*.json')):
        if path.name.endswith('-verification.json'):
            continue
        if path.name in {'three-case-http-verification.json'}:
            continue
        data = json.loads(path.read_text(encoding='utf-8'))
        if not isinstance(data, list):
            raise ValueError(f'{path}: manifest must be a JSON list')
        manifests.append((path, data))
    return manifests


def verify_manifests(manifests, inventory):
    expected = {int(row['id']): row for row in inventory['problems']}
    designs = {}
    errors = []
    for path, rows in manifests:
        records = {}
        verification = path.with_name(path.stem + '-verification.json')
        if not verification.exists():
            errors.append(f'{path.name}: missing verification report')
        else:
            report = json.loads(verification.read_text(encoding='utf-8'))
            if report.get('status') != 'passed' or report.get('problemCount') != len(rows) or report.get('caseCount') != len(rows) * 2:
                errors.append(f'{path.name}: verification is not a complete passed report')
            if report.get('manifestFingerprint') != fingerprint(rows):
                errors.append(f'{path.name}: stale or missing manifest fingerprint; rerun verification')
            if len(report.get('cases', [])) != len(rows) * 2 or report.get('failures'):
                errors.append(f'{path.name}: verification records incomplete or contain failures')
            for record in report.get('cases', []):
                key = (record.get('problemId'), record.get('ordinal'))
                if key in records:
                    errors.append(f'{path.name}: duplicate verification record {key}')
                records[key] = record
        for design in rows:
            try:
                problem_id = int(design['problemId'])
                cases = design['cases']
                if problem_id not in expected:
                    raise ValueError('not in active inventory')
                if problem_id in designs:
                    raise ValueError('duplicate manifest entry')
                if [case.get('ordinal') for case in cases] != [2, 3]:
                    raise ValueError('edge ordinals must be [2,3]')
                basic = expected[problem_id]['init_sql'].strip()
                sqls = [basic, *(str(case.get('initSql') or '').strip() for case in cases)]
                if any(not sql for sql in sqls) or len(set(sqls)) != 3:
                    raise ValueError('basic/edge datasets must be non-empty and distinct')
                if any(not case.get('expectedColumns') for case in cases):
                    raise ValueError('missing independently recorded expected columns')
                if any(not isinstance(case.get('expectedRows'), list) for case in cases):
                    raise ValueError('missing independently recorded expected rows')
                if any(any(not isinstance(row, list) or len(row) != len(case['expectedColumns'])
                           for row in case['expectedRows']) for case in cases):
                    raise ValueError('expected row widths must match expected columns')
                if any('expectedDerivation' not in case or not case['expectedDerivation'].strip() for case in cases):
                    raise ValueError('missing independent expected derivation')
                if any(not case.get('wrongSql') or not case.get('whyWrong') for case in cases):
                    raise ValueError('missing wrong-query probe')
                for case in cases:
                    proof = records.get((problem_id, case['ordinal']), {})
                    if (proof.get('caseFingerprint') != case_fingerprint(design, case, expected[problem_id])
                            or proof.get('passed') is not True or proof.get('wrongQueryRejected') is not True
                            or proof.get('wrongQueryError') or proof.get('constraintsChecked') is not True):
                        raise ValueError(f"edge {case['ordinal']} lacks current executed verification evidence")
                designs[problem_id] = design
            except Exception as exc:
                errors.append(f'{path.name}/{design.get("problemId")}: {exc}')
    missing = sorted(set(expected) - set(designs))
    if missing:
        errors.append(f'missing active problems: {missing[:20]} (total {len(missing)})')
    return designs, errors


def snapshot(connection, destination, problem_ids):
    with connection.cursor() as cursor:
        placeholders = ','.join(['%s'] * len(problem_ids))
        cursor.execute(f'SELECT * FROM problem WHERE id IN ({placeholders}) ORDER BY id', problem_ids)
        problems = cursor.fetchall()
        cursor.execute(f'SELECT problem_id, ordinal, init_sql FROM problem_testcase WHERE problem_id IN ({placeholders}) ORDER BY problem_id, ordinal', problem_ids)
        testcases = cursor.fetchall()
    destination.parent.mkdir(parents=True, exist_ok=True)
    with destination.open('x', encoding='utf-8') as output:
        output.write(json.dumps({'createdAt': datetime.datetime.now(datetime.timezone.utc).isoformat(),
                                'problems': problems, 'testcases': testcases},
                               ensure_ascii=False, indent=2, default=serializable) + '\n')


def verify_basic_report(report, designs, inventory):
    sources = {int(row['id']): row for row in inventory['problems']}
    errors = []
    records = report.get('cases', [])
    if (report.get('status') != 'passed' or report.get('failures')
            or report.get('problemCount') != len(sources) or len(records) != len(sources)):
        errors.append('Basic reference verification must pass for the complete active inventory')
    seen = set()
    for record in records:
        pid = record.get('problemId')
        if pid in seen or pid not in sources:
            errors.append(f'Unexpected or duplicate basic verification record: {pid}')
            continue
        seen.add(pid)
        source = sources[pid]
        answer = designs.get(pid, {}).get('proposedAnswerSql') or source['answer_sql']
        if (record.get('passed') is not True or record.get('sourceFingerprint') != source_fingerprint(source)
                or record.get('answerFingerprint') != fingerprint(answer)
                or record.get('basicFingerprint') != fingerprint(source['init_sql'])
                or record.get('sampleFingerprint') != fingerprint(source.get('sample_output'))
                or record.get('reviewedBasicExpectedFingerprint') != fingerprint(designs.get(pid, {}).get('reviewedBasicExpected'))):
            errors.append(f'Problem {pid}: stale or failing basic/reference proof')
    if seen != set(sources):
        errors.append('Basic reference verification has missing active problems')
    return errors


def install(connection, designs, inventory, backup, metadata_review=None):
    ids = sorted(designs)
    sources = {int(row['id']): row for row in inventory['problems']}
    try:
        with connection.cursor() as cursor:
            connection.begin()
            # Lock before checking or backing up so teacher edits cannot be
            # silently overwritten between the check and testcase replacement.
            cursor.execute('SELECT * FROM problem WHERE status=1 ORDER BY id FOR UPDATE')
            live = {int(row['id']): row for row in cursor.fetchall()}
            if set(live) != set(sources):
                raise RuntimeError('Live active problem IDs changed; re-export and finish current inventory')
            # A previous successful installation may already contain the reviewed
            # reference. Accept that exact version, never unrelated teacher edits.
            changed = []
            metadata_updates = {}
            for pid in ids:
                candidate = dict(live[pid])
                source = sources[pid]
                review = (metadata_review or {}).get(str(pid), {})
                updates = {}
                for field, values in review.items():
                    if field not in {'description', 'sample_input', 'sample_output', 'answer_sql'}:
                        raise RuntimeError(f'Unsupported reviewed metadata field: {field}')
                    expected = (designs[pid].get('proposedAnswerSql') or source[field]) if field == 'answer_sql' else source[field]
                    if values['after'] != expected:
                        raise RuntimeError(f'Problem {pid}: metadata review differs from inventory')
                    if candidate[field] not in (values['before'], values['after']):
                        raise RuntimeError(f'Problem {pid}: live {field} was independently edited')
                    candidate[field] = values['after']
                    updates[field] = values['after']
                metadata_updates[pid] = updates
                if designs[pid].get('reviewedBasicExpected'):
                    if live[pid]['sample_output'] not in (source['sample_output'], reviewed_sample(designs[pid])):
                        raise RuntimeError(f'Problem {pid}: live sample_output was independently edited')
                reviewed_source = dict(source, answer_sql=designs[pid].get('proposedAnswerSql') or source['answer_sql'])
                if source_fingerprint(candidate) not in {source_fingerprint(source), source_fingerprint(reviewed_source)}:
                    changed.append(pid)
            if changed:
                raise RuntimeError(f'Live problem content changed since design: {changed}; do not overwrite teacher edits')
            cursor.execute('SELECT id FROM problem_testcase ORDER BY id FOR UPDATE')
            cursor.fetchall()
            snapshot(connection, backup, ids)
            for problem_id in ids:
                source = live[problem_id]
                design = designs[problem_id]
                for field, value in metadata_updates[problem_id].items():
                    cursor.execute(f'UPDATE problem SET {field}=%s, updated_at=NOW() WHERE id=%s',
                                   (value, problem_id))
                answer = design.get('proposedAnswerSql') or source['answer_sql']
                if answer != source['answer_sql']:
                    cursor.execute('UPDATE problem SET answer_sql=%s, updated_at=NOW() WHERE id=%s',
                                   (answer, problem_id))
                if design.get('reviewedBasicExpected') and problem_id in sources:
                    sample = reviewed_sample(design)
                    cursor.execute('UPDATE problem SET sample_output=%s, updated_at=NOW() WHERE id=%s', (sample, problem_id))
                cursor.execute('DELETE FROM problem_testcase WHERE problem_id=%s', (problem_id,))
                rows = [(problem_id, 1, source['init_sql']),
                        (problem_id, 2, design['cases'][0]['initSql'].strip()),
                        (problem_id, 3, design['cases'][1]['initSql'].strip())]
                cursor.executemany('INSERT INTO problem_testcase(problem_id, ordinal, init_sql, created_at) VALUES(%s,%s,%s,NOW())', rows)
                if cursor.rowcount != 3:
                    raise RuntimeError(f'problem {problem_id} did not receive three datasets')
            connection.commit()
    except Exception:
        connection.rollback()
        raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--manifest-dir', type=pathlib.Path, default=pathlib.Path('outputs/testcases'))
    parser.add_argument('--inventory', type=pathlib.Path, default=pathlib.Path('staging/three-case-problems.json'))
    parser.add_argument('--mysql-container', default='wesqltest_sql-mysql-1')
    parser.add_argument('--basic-report', type=pathlib.Path, default=pathlib.Path('outputs/testcases/basic-reference-verification.json'))
    parser.add_argument('--install', action='store_true')
    parser.add_argument('--backup', type=pathlib.Path)
    parser.add_argument('--metadata-review', type=pathlib.Path,
                        help='Explicit before/after metadata review; rejects independently edited live content')
    args = parser.parse_args()
    inventory = json.loads(args.inventory.read_text(encoding='utf-8'))
    manifests = load_manifests(args.manifest_dir)
    designs, errors = verify_manifests(manifests, inventory)
    if not args.basic_report.exists():
        errors.append('Missing complete unchanged-basic/reference verification report')
    else:
        errors.extend(verify_basic_report(json.loads(args.basic_report.read_text(encoding='utf8')), designs, inventory))
    result = {'manifestFiles': len(manifests), 'designedProblems': len(designs), 'activeProblems': len(inventory['problems']),
              'errors': errors, 'status': 'ready' if not errors else 'blocked'}
    if errors or not args.install:
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0 if not errors else 1
    connection = local_connection(args.mysql_container)
    backup = args.backup or pathlib.Path('outputs/testcases') / ('three-case-backup-' + datetime.datetime.now().strftime('%Y%m%d-%H%M%S') + '.json')
    try:
        with connection.cursor() as cursor:
            cursor.execute('SELECT DATABASE() AS database_name')
            if cursor.fetchone()['database_name'] != 'student_oj':
                raise RuntimeError('Installer must connect to the explicitly selected local student_oj database')
        metadata_review = None if args.metadata_review is None else json.loads(args.metadata_review.read_text(encoding='utf8'))
        install(connection, designs, inventory, backup, metadata_review)
        result.update(status='installed', backup=str(backup), fingerprint=digest(json.dumps(designs, sort_keys=True, ensure_ascii=False)))
        print(json.dumps(result, ensure_ascii=False, indent=2))
    finally:
        connection.close()
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
