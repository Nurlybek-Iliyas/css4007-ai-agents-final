"""Run the synthetic mail benchmark against the configured real model (API usage)."""
import json
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
from study_radar.core import AppError, load_config, require
from study_radar.mail_triage import triage_mail


def main():
    fixture = json.loads((ROOT / 'data/fixtures/mail-demo.json').read_text())
    config = load_config(ROOT / '.env')
    try:
        result = triage_mail(fixture['messages'], fixture['checked_at'],
                             require(config, 'OPENAI_API_KEY'), config.get('LLM_MODEL', 'gpt-5.4-mini'))
        rows = {r['source_id']: r for group in result['groups'].values() for r in group}
        mismatches = []
        for sid, expected in fixture['expected'].items():
            observed = {key: rows[sid][key] for key in expected}
            if observed != expected:
                mismatches.append({'id': sid, 'expected': expected, 'observed': observed})
        print(json.dumps({'synthetic': True, 'cases': len(rows),
                          'priority_matches': sum(rows[s]['priority'] == e['priority'] for s,e in fixture['expected'].items()),
                          'mismatches': mismatches,
                          'note': 'Small authored benchmark, not a real-mail quality guarantee. Inspect mismatches manually.'},
                         ensure_ascii=False, indent=2))
        return 0 if not mismatches else 1
    except AppError as exc:
        print(json.dumps({'completed': False, 'error': str(exc)},ensure_ascii=False))
        return 2

if __name__ == '__main__':
    raise SystemExit(main())
