"""Evaluate synthetic mail with a real model. No live Gmail access."""
import argparse
import hashlib
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
from study_radar.core import AppError, load_config, require
from study_radar.mail_triage import triage_mail
from study_radar.evaluation import score_mail


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--suite', choices=['development', 'week15'], default='development')
    args = parser.parse_args()
    filename = 'mail-demo.json' if args.suite == 'development' else 'mail-eval-week15.json'
    raw = (ROOT / 'data/fixtures' / filename).read_bytes()
    fixture = json.loads(raw)
    config = load_config(ROOT / '.env')
    model = config.get('LLM_MODEL', 'gpt-5.4-mini')
    started = time.monotonic()
    metadata = {'synthetic': True, 'suite': args.suite, 'model': model,
                'run_at': datetime.now(timezone.utc).isoformat(),
                'fixture_sha256': hashlib.sha256(raw).hexdigest(),
                'classifier_sha256': hashlib.sha256((ROOT/'src/study_radar/mail_triage.py').read_bytes()).hexdigest()}
    try:
        result = triage_mail(fixture['messages'], fixture['checked_at'], require(config, 'OPENAI_API_KEY'), model)
        score = score_mail(fixture['expected'], result)
        print(json.dumps(dict(metadata, completed=True, **score,
                             elapsed_seconds=round(time.monotonic()-started, 2),
                             note='Small authored synthetic evaluation, not independent real-mail accuracy; no prompt tuning during this run.'),
                         ensure_ascii=False, indent=2))
        return 0 if not score['mismatches'] else 1
    except AppError as exc:
        print(json.dumps(dict(metadata, completed=False, error=str(exc)), ensure_ascii=False))
        return 2

if __name__ == '__main__':
    raise SystemExit(main())
