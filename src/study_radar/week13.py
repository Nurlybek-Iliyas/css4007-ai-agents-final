"""Week 13: evidence-linked, read-only Gmail classification."""
import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
from .core import AppError, load_config, require
from .google_sources import google_token, GoogleReader
from .mail_triage import triage_mail, LEVELS

ROOT = Path(__file__).resolve().parents[2]


def render(result):
    lines = [result['mode'], 'Проанализировано писем: ' + str(sum(result['counts'].values()))]
    for level, label in list(LEVELS.items()) + [('uncertain', '❓ Нужно уточнить'), ('excluded', 'Реклама / нерелевантное')]:
        rows = result['groups'][level]
        lines.append('\n' + label + ' — ' + str(len(rows)))
        for row in rows:
            lines.extend(['• ' + row['subject'], '  ' + row['summary'], '  Почему: ' + row['reason']])
            if row.get('audience_warning'):
                lines.append('  Уточнение: ' + row['audience_warning'])
            if row.get('applicability'):
                lines.append('  Кому относится: ' + row['applicability'])
            if row['action']:
                lines.append('  Что сделать: ' + row['action'])
            if row['date_quote']:
                lines.append('  Дата из письма (уточнить): ' + row['date_quote'])
            timing = row.get('temporal_hint')
            if timing and timing['candidate_date']:
                lines.append('  День относительно получения письма (предположительно): ' + timing['candidate_date'])
            if row.get('date_warning'):
                lines.append('  Уточнение: ' + row['date_warning'])
            lines.extend(['  Основание: ' + row['evidence'], '  ' + row['url']])
    lines.append('\nОграничения: ' + ' '.join(result['limitations']))
    if result['coverage']['truncated']:
        lines.append('ВНИМАНИЕ: лимит обрезал выборку; проверены не все письма за период.')
    if result['coverage']['failed_messages']:
        lines.append('ВНИМАНИЕ: часть писем не удалось прочитать: ' + str(result['coverage']['failed_messages']))
    return '\n'.join(lines)


def main(argv):
    parser = argparse.ArgumentParser(description='Три класса важности Gmail. Живой анализ передаёт темы/фрагменты в OpenAI.')
    parser.add_argument('--demo', action='store_true', help='Синтетические письма; вызов OpenAI API')
    parser.add_argument('--allow-private-data', action='store_true', help='Разрешить передачу тем, отправителей и фрагментов выбранных писем в OpenAI')
    parser.add_argument('--days', type=int, default=3)
    parser.add_argument('--limit', type=int, default=10)
    parser.add_argument('--json', action='store_true')
    args = parser.parse_args(argv)
    try:
        if not 1 <= args.days <= 30 or not 1 <= args.limit <= 20:
            raise AppError('Допустимо 1–30 дней и 1–20 писем.')
        if not args.demo and not args.allow_private_data:
            raise AppError('Для анализа личных писем нужен --allow-private-data. Без отправки личных данных: mail-triage --demo.')
        config = load_config(ROOT / '.env')
        key = require(config, 'OPENAI_API_KEY')
        model = config.get('LLM_MODEL', 'gpt-5.4-mini')
        if args.demo:
            fixture = json.loads((ROOT / 'data/fixtures/mail-demo.json').read_text())
            messages, now = fixture['messages'], fixture['checked_at']
            coverage = {'truncated': False, 'failed_messages': 0, 'synthetic': True}
        else:
            reader = GoogleReader(google_token(ROOT / '.private', 'gmail'))
            mail = reader.recent_mail(args.days, args.limit)
            messages, now = mail['messages'], mail['window_end']
            coverage = {k: mail[k] for k in ['window_start', 'window_end', 'truncated', 'failed_messages']}
        result = triage_mail(messages, now, key, model)
        result.update(mode='SYNTHETIC DEMO' if args.demo else 'LIVE GMAIL — MODEL CLASSIFICATION',
                      checked_at=now, coverage=coverage, model=model)
        print(json.dumps(result, ensure_ascii=False, indent=2) if args.json else render(result))
        return 0
    except AppError as exc:
        print('Ошибка: ' + str(exc))
        return 1
    except (OSError, ValueError, TypeError, KeyError):
        print('Ошибка локальных данных или формата ответа; секреты скрыты.')
        return 1
