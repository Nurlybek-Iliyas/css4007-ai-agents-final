"""Deterministic scoring of authored labels; does not establish real-world accuracy."""
from .core import AppError


def score_mail(expected, result):
    rows = [row for group in result['groups'].values() for row in group]
    by_id = {row['source_id']: row for row in rows}
    if len(by_id) != len(rows) or set(by_id) != set(expected):
        raise AppError('Набор результатов не совпадает с размеченными примерами.')
    mismatches, confusion = [], {}
    relevant = {'critical', 'important'}
    expected_relevant = predicted_relevant = correct_relevant = 0
    ads = ads_raised = priority_matches = 0
    for sid, label in expected.items():
        wanted, got = label['priority'], by_id[sid]['priority']
        confusion.setdefault(wanted, {})[got] = confusion.get(wanted, {}).get(got, 0) + 1
        priority_matches += wanted == got
        expected_relevant += wanted in relevant
        predicted_relevant += got in relevant
        correct_relevant += wanted in relevant and got in relevant
        ads += wanted == 'excluded'
        ads_raised += wanted == 'excluded' and got in relevant
        observed = {key: by_id[sid].get(key) for key in label}
        if observed != label:
            mismatches.append({'id': sid, 'expected': label, 'observed': observed})
    return {'cases': len(rows), 'priority_matches': priority_matches,
            'priority_accuracy': priority_matches / len(rows) if rows else None,
            'important_or_critical_recall': correct_relevant / expected_relevant if expected_relevant else None,
            'important_or_critical_precision': correct_relevant / predicted_relevant if predicted_relevant else None,
            'expected_important_or_critical': expected_relevant,
            'expected_ads': ads, 'ads_promoted_to_important_or_critical': ads_raised,
            'confusion_matrix': confusion, 'mismatches': mismatches}


def score_agent(case, result):
    """Observable completion/coverage/selection checks; no hidden reasoning judgement."""
    checks = {'finished': result['finished'] and result['stop_reason'] == 'finished',
              'within_budget': result['model_requests'] <= result['max_steps'],
              'goal_preserved': result['goal'] == case['question']}
    successful = {t['tool'] for t in result['trace'] if t['status'] == 'ok'}
    ids = {r['id'] for r in result['items']}
    checks['required_tools_succeeded'] = set(case['required_tools']) <= successful
    checks['required_records_selected'] = set(case['required_ids']) <= ids
    checks['forbidden_records_absent'] = not (set(case['forbidden_ids']) & ids)
    checks['coverage_matches'] = set(result['not_checked']) == set(case['expected_unchecked'])
    checks['no_unexpected_errors'] = all(t['tool'] in case['allowed_errors'] for t in result['trace'] if t['status'] != 'ok')
    if case.get('all_courses'):
        checks['no_unread_discovered_courses'] = not any(result['courses_not_read'].values())
    if 'allowed_tools' in case:
        checks['respects_source_scope'] = all(t['tool'] in case['allowed_tools'] for t in result['trace'])
    return {'passed': all(checks.values()), 'checks': checks}
