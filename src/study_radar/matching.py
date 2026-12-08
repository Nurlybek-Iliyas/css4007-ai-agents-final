"""Read-only relationship hints from original source text, never automatic merging."""
import json
import re
import unicodedata
from html import unescape
from pathlib import Path
from urllib.parse import urlsplit


def canonical_assignment_url(value):
    if not isinstance(value, str):
        return None
    try:
        url = urlsplit(unescape(value).rstrip('.,;'))
        if url.scheme != 'https' or url.username or url.password or url.netloc != url.hostname:
            return None
        path = url.path.rstrip('/')
        if url.hostname == 'canvas.narxoz.kz' and re.fullmatch(r'/courses/[0-9]+/assignments/[0-9]+', path):
            return url.hostname + path
        if url.hostname == 'classroom.google.com' and re.fullmatch(r'/c/[A-Za-z0-9_-]+/a/[A-Za-z0-9_-]+/details', path):
            return url.hostname + path
    except (ValueError, TypeError):
        pass
    return None


def normalized(value):
    return ' '.join(unicodedata.normalize('NFC', unescape(value)).casefold().split())


def relate_records(records, max_links=100):
    assignments = [r for r in records if r.get('id', '').startswith(('canvas:', 'classroom:'))]
    messages = [r for r in records if r.get('id', '').startswith('gmail:')]
    links = []
    for mail in messages:
        # Deliberately ignore generated summary, reason, action and generated date fields.
        texts = [mail.get('source_subject', ''), mail.get('source_snippet', '')]
        urls = {key: raw for text in texts for raw in re.findall(r'https://[^\s<>"\[\]]+', unescape(text))
                if (key := canonical_assignment_url(raw.rstrip(').,;'))) is not None}
        strong = [(r, canonical_assignment_url(r.get('url'))) for r in assignments
                  if canonical_assignment_url(r.get('url')) in urls]
        if strong:
            for row, key in strong:
                links.append({'message_id': mail['id'], 'assignment_id': row['id'], 'assignment_title': row.get('title'),
                              'basis': 'explicit_source_link', 'evidence': urls[key], 'ambiguous': len(strong) > 1,
                              'requires_review': True,
                              'note': 'Письмо содержит ссылку на эту работу. Это не подтверждает перенос срока или статус сдачи.'})
            continue
        candidates = []
        for row in assignments:
            title = normalized(row.get('title', ''))
            # Avoid matching very short/common labels; exact word boundaries, no fuzzy similarity.
            if len(title) < 5:
                continue
            for text in texts:
                if re.search(r'(?<!\w)' + re.escape(title) + r'(?!\w)', normalized(text)):
                    candidates.append((row, text))
                    break
        for row, evidence in candidates:
            links.append({'message_id': mail['id'], 'assignment_id': row['id'], 'assignment_title': row.get('title'),
                          'basis': 'title_candidate', 'evidence': evidence[:2000], 'ambiguous': len(candidates) > 1,
                          'requires_review': True,
                          'note': 'Совпало только название; проверь курс и исходное письмо. Записи не объединены.'})
    return {'links': links[:max_links], 'truncated': len(links) > max_links,
            'automatic_merges': 0, 'scope': 'Только прочитанные записи и исходные темы/фрагменты писем; без тела и вложений.'}


def main():
    fixture = json.loads((Path(__file__).resolve().parents[2] / 'data/fixtures/matching-demo.json').read_text())
    failures = []
    for case in fixture['cases']:
        actual = relate_records(case['records'])
        observed = [{'assignment_id': r['assignment_id'], 'basis': r['basis'], 'ambiguous': r['ambiguous']} for r in actual['links']]
        if observed != case['expected']:
            failures.append(case['name'])
    print(json.dumps({'mode': 'OFFLINE SYNTHETIC MATCHING DEMO', 'cases': len(fixture['cases']),
                      'passed': len(fixture['cases'])-len(failures), 'failed_cases': failures,
                      'example': relate_records(fixture['cases'][0]['records']),
                      'note': 'Это авторские проверочные примеры, не оценка точности на реальной почте.'}, ensure_ascii=False, indent=2))
    return int(bool(failures))
