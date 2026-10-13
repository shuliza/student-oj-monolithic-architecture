"""Content fingerprints shared by testcase verification and installation."""
import hashlib
import json


SOURCE_FIELDS = ('id', 'title', 'description', 'init_sql', 'answer_sql', 'status')


def fingerprint(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True,
                                     separators=(',', ':')).encode('utf8')).hexdigest()


def source_fingerprint(problem):
    return fingerprint({field: problem.get(field) for field in SOURCE_FIELDS})


def case_fingerprint(design, case, problem):
    return fingerprint({'source': source_fingerprint(problem), 'case': case,
                        'answerSql': design.get('proposedAnswerSql') or problem['answer_sql']})
