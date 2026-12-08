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
