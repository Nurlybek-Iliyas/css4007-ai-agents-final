#!/usr/bin/env python3
"""Local-only web interface for the existing read-only StudyRadar agent."""
import json
import sys
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / 'src'))
from study_radar.agent import MAX_STEPS, Sources, run_agent, requested_days  # noqa: E402
from study_radar.core import AppError, load_config, require  # noqa: E402
from study_radar.mail_triage import triage_mail  # noqa: E402

PAGE = (ROOT / 'web' / 'index.html').read_bytes()
MAX_BODY = 8192


def build_result(data):
    if not isinstance(data, dict) or set(data) != {'question', 'demo', 'consent', 'all_courses', 'view', 'mode'}:
        raise AppError('Invalid request fields.')
    question, demo, consent = data['question'], data['demo'], data['consent']
    if not isinstance(question, str) or not question.strip() or len(question) > 4000:
        raise AppError('Enter a question (up to 4000 characters).')
    if type(demo) is not bool or type(consent) is not bool or type(data['all_courses']) is not bool:
        raise AppError('Invalid options.')
    if data['mode'] not in ('agent', 'mail'):
        raise AppError('Invalid mode.')
    if data['view'] not in ('auto', 'attention', 'all'):
        raise AppError('Invalid view.')
    if not demo and not consent:
        raise AppError('Confirm private-data use before a live run.')
    config = load_config(ROOT / '.env')
    now = datetime(2026, 12, 1, 5, tzinfo=timezone.utc) if demo else datetime.now(timezone.utc)
    window = requested_days(question)
    mail_days = window or 3
    upcoming_days = window or 7
    if data['mode'] == 'mail':
        return mail_report(config, now, mail_days, demo)
    sources = Sources(config, now, days=upcoming_days, mail_days=mail_days, limit=20, demo=demo)
    result = run_agent(question, sources, require(config, 'OPENAI_API_KEY'),
                       config.get('LLM_MODEL', 'gpt-5.4-mini'), max_steps=MAX_STEPS,
                       all_courses=data['all_courses'], view=data['view'])
    # Keep raw observed records in the agent, not the browser response.
    result.pop('observed_records', None)
    return result


def mail_report(config, now, days, demo):
    sources = Sources(config, now, mail_days=days, limit=50, demo=demo)
    if demo:
        source = sources.execute('gmail_messages', {})
        rows = source['records']
        truncated = False
        failed = 0
    else:
        mail = sources.google('gmail').recent_mail(days=days, limit=50, now=now)
        rows = []
        for start in range(0, len(mail['messages']), 20):
            batch = mail['messages'][start:start+20]
            answer = triage_mail(batch, now.isoformat(), require(config, 'OPENAI_API_KEY'),
                                 config.get('LLM_MODEL', 'gpt-5.4-mini'))
            for priority, group in answer['groups'].items():
                rows.extend(dict(item, id=item['source_id'], priority=priority) for item in group)
        truncated, failed = mail['truncated'], mail['failed_messages']
    levels = ('critical', 'important', 'informational', 'uncertain', 'excluded')
    groups = {level: [row for row in rows if row.get('priority') == level] for level in levels}
    return {'mode': 'MAIL SUMMARY', 'mail_days': days, 'mail_groups': groups,
            'mail_counts': {level: len(group) for level, group in groups.items()},
            'mail_total': len(rows), 'mail_truncated': truncated,
            'mail_failed': failed, 'checked_at': now.isoformat(),
            'mail_complete': not truncated and failed == 0,
            'mail_limit': 50, 'demo': demo}


class Handler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        # Do not put personal questions or source text in server logs.
        pass

    def reply(self, status, body, content_type='application/json; charset=utf-8'):
        if isinstance(body, dict):
            body = json.dumps(body, ensure_ascii=False).encode('utf-8')
        self.send_response(status)
        self.send_header('Content-Type', content_type)
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('Content-Security-Policy', "default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; connect-src 'self'; base-uri 'none'; form-action 'none'")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == '/':
            self.reply(200, PAGE, 'text/html; charset=utf-8')
        else:
            self.reply(404, {'error': 'Not found.'})

    def do_POST(self):
        if self.path != '/api/agent':
            return self.reply(404, {'error': 'Not found.'})
        origin = self.headers.get('Origin', '')
        expected = 'http://127.0.0.1:%s' % self.server.server_port
        if origin != expected:
            return self.reply(403, {'error': 'Invalid origin.'})
        if self.headers.get('Content-Type', '').split(';')[0].strip() != 'application/json':
            return self.reply(415, {'error': 'JSON required.'})
        try:
            size = int(self.headers.get('Content-Length', '0'))
            if not 1 <= size <= MAX_BODY:
                return self.reply(413, {'error': 'Request too large.'})
            data = json.loads(self.rfile.read(size))
            result = build_result(data)
            self.reply(200, result)
        except (AppError, ValueError, TypeError, UnicodeDecodeError) as exc:
            # AppError messages contain no credentials or provider bodies.
            self.reply(400, {'error': str(exc) if isinstance(exc, AppError) else 'Invalid request.'})
        except (OSError, KeyError):
            self.reply(500, {'error': 'Source or configuration error. Check the terminal.'})


def main():
    import argparse
    parser = argparse.ArgumentParser(description='StudyRadar local web interface')
    parser.add_argument('--port', type=int, default=8765)
    args = parser.parse_args()
    if not 1024 <= args.port <= 65535:
        parser.error('Choose a port from 1024 to 65535.')
    server = HTTPServer(('127.0.0.1', args.port), Handler)
    print('StudyRadar: http://127.0.0.1:%s' % args.port, flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == '__main__':
    main()
