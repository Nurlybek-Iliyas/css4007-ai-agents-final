"""First Calendar workflow: dated Gmail invitations, preview, explicit confirmation.
No model dates, guest invitations, rescheduling or deletion.
"""
import argparse
import hashlib
import json
import os
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import quote
from zoneinfo import ZoneInfo
from .core import AppError, request_json
from .google_sources import GoogleReader, google_token, resource_id

ROOT = Path(__file__).resolve().parents[2]
BASE = 'https://www.googleapis.com/calendar/v3'
MONTHS = dict(zip(['янв','фев','мар','апр','май','июн','июл','авг','сен','окт','ноя','дек'], range(1,13)))
PATTERN = re.compile(r'^(?:Приглашение|Назначена встреча):\s*(?P<title>.+?)\s+-\s+(?:пн|вт|ср|чт|пт|сб|вс),?\s*'
                     r'(?P<day>\d{1,2})\s+(?P<month>[а-яё]+)\.?\s+(?P<year>20\d{2})\s+'
                     r'(?P<start>\d{1,2}(?::\d{2})?(?:AM|PM))\s*-\s*'
                     r'(?P<end>\d{1,2}(?::\d{2})?(?:AM|PM))\s*'
                     r'\(GMT(?P<offset>[+-]\d{1,2}(?::\d{2})?)\)(?:\s*\([^\n]*\))?\s*$', re.I)


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(',', ':')).encode()).hexdigest()


def aware(value):
    parsed = datetime.fromisoformat(value.replace('Z', '+00:00'))
    if parsed.tzinfo is None:
        raise AppError('Нужен явный часовой пояс.')
    return parsed


def parse_invitation(mail, now):
    subject = mail.get('subject', '')
    match = PATTERN.fullmatch(subject)
    if not match:
        return None, 'Нет поддерживаемого приглашения с полной датой, временем начала/конца и GMT.'
    # Recognize this explicit venue alternative without removing other conditions.
    snippet = mail.get('snippet', '')
    venue_pattern = r'\(At lesson venue,\s*if not during the lesson time,\s*at openspace\)'
    venue = re.search(venue_pattern, snippet, re.I)
    condition_text = re.sub(venue_pattern, '', snippet, flags=re.I)
    # A conservative guard; human review is still required for every proposed event.
    if re.search(r'\b(если|только|if|only|егер)\b|енгізген студент', condition_text, re.I):
        return None, 'В тексте есть условие; нужно уточнить применимость вручную.'
    try:
        g = match.groupdict()
        parts = g['offset'][1:].split(':')
        hour, minute = int(parts[0]), int(parts[1]) if len(parts) == 2 else 0
        if hour > 14 or minute > 59 or (hour == 14 and minute):
            raise ValueError()
        offset = timedelta(hours=hour, minutes=minute) * (-1 if g['offset'][0] == '-' else 1)
        zone = timezone(offset)
        month = MONTHS[g['month'][:3].lower()]
        def at(value):
            value = value.upper()
            clock = datetime.strptime(value, '%I:%M%p' if ':' in value else '%I%p')
            return datetime(int(g['year']), month, int(g['day']), clock.hour, clock.minute, tzinfo=zone)
        start, end = at(g['start']), at(g['end'])
        if end <= start:
            return None, 'Конец не позже начала; перенос через полночь не предполагается.'
        if start <= now or start > now + timedelta(days=365):
            return None, 'Событие уже началось или находится дальше года.'
        title = g['title'].strip()
        mid = mail['id'].removeprefix('gmail:')
        resource_id(mid)
        event = {'id': 'sr' + digest({'source': mail['id']}), 'summary': title,
                 'start': {'dateTime': start.isoformat()}, 'end': {'dateTime': end.isoformat()},
                 'description': 'Предложено StudyRadar из письма. Проверь исходные условия.\n' +
                                'https://mail.google.com/mail/u/0/#all/' + quote(mid, safe=''),
                 'reminders': {'useDefault': False, 'overrides': [{'method': 'popup', 'minutes': 30}]},
                 'extendedProperties': {'private': {'studyRadarSource': digest(mail['id'])}}}
        if venue:
            event['location'] = venue.group(0)[1:-1]
        return {'source_id': mail['id'], 'source_subject': subject,
                'source_fingerprint': digest({'subject':subject,'snippet':mail.get('snippet','')}),
                'event': event}, None
    except (KeyError, ValueError, TypeError):
        return None, 'Дата приглашения не распознана однозначно.'


def title_key(title):
    # Google mail may append the student's name to the actual meeting title.
    return ' '.join(re.sub(r'\s*\([^()]*\)\s*$', '', title).casefold().split())


def same_time(event, proposed):
    try:
        return all(aware(event[k]['dateTime']) == aware(proposed[k]['dateTime']) for k in ['start','end'])
    except (KeyError, ValueError, TypeError):
        return False


def same_reminders(actual, expected):
    if not isinstance(actual, dict) or not isinstance(expected, dict):
        return False
    # Google omits empty overrides; ordering of independent reminders is immaterial.
    try:
        def normalized(value):
            return value.get('useDefault'), sorted((r['method'], r['minutes']) for r in value.get('overrides', []))
        return normalized(actual) == normalized(expected)
    except (KeyError, TypeError):
        return False


def decision(proposed, existing):
    event = proposed['event']
    live = [x for x in existing if x.get('status') != 'cancelled']
    matches = []
    for other in live:
        same_source = other.get('id') == event['id'] or other.get('extendedProperties', {}).get('private', {}).get('studyRadarSource') == event['extendedProperties']['private']['studyRadarSource']
        same_title = title_key(other.get('summary','')) == title_key(event['summary'])
        if same_source or same_title:
            matches.append(other)
    if any(same_time(other, event) for other in matches):
        return 'duplicate'
    if matches:
        return 'possible_change'
    for other in live:
        # An opaque/all-day event in the returned time window is conservatively blocked.
        try:
            start = aware(other['start']['dateTime'])
            end = aware(other['end']['dateTime'])
        except (KeyError, ValueError, TypeError):
            try:
                day = aware(event['start']['dateTime']).astimezone(ZoneInfo('Asia/Almaty')).date().isoformat()
                if other['start']['date'] <= day < other['end']['date']:
                    return 'conflict'
                continue
            except (KeyError, TypeError):
                return 'conflict'
        if start < aware(event['end']['dateTime']) and end > aware(event['start']['dateTime']):
            return 'conflict'
    return 'create'


class Calendar:
    def __init__(self, token, transport=request_json):
        self.token, self.transport = token, transport
        self.reader = GoogleReader(token, transport)

    def primary(self):
        result = self.reader.get(BASE + '/users/me/calendarList/primary')
        if not isinstance(result.get('id'), str) or result.get('accessRole') != 'owner':
            raise AppError('Ожидается основной календарь, которым ты владеешь.')
        return result['id']

    def events(self, calendar_id, now):
        return self.reader.pages(BASE + '/calendars/' + quote(calendar_id, safe='') + '/events',
                                 {'timeMin': (now-timedelta(days=30)).isoformat(),
                                  'timeMax': (now+timedelta(days=366)).isoformat(),
                                  'singleEvents': 'true', 'maxResults': 250}, 'items')

    def create_verified(self, calendar_id, event):
        path = BASE + '/calendars/' + quote(calendar_id, safe='') + '/events'
        try:
            self.transport(path + '?sendUpdates=none', self.token, event)
            actual = self.reader.get(path + '/' + event['id'])
        except AppError:
            raise AppError('Результат записи не подтверждён. Создай новый план: повторная проверка найдёт возможное созданное событие.') from None
        if (actual.get('id') != event['id'] or actual.get('summary') != event['summary']
                or actual.get('status') == 'cancelled' or not same_time(actual, event)
                or actual.get('description') != event['description']
                or actual.get('location', '') != event.get('location', '')
                or not same_reminders(actual.get('reminders'), event['reminders'])
                or actual.get('extendedProperties', {}).get('private') != event['extendedProperties']['private']):
            raise AppError('Событие записано, но проверка полей не прошла. Проверь календарь и создай новый план.')
        return {'id': actual['id'], 'verified': True, 'url': actual.get('htmlLink')}


def make_plan(messages, calendar_id, existing, now, coverage, demo=False):
    rows, skipped = [], []
    checked = list(existing)
    for message in messages:
        candidate, reason = parse_invitation(message, now)
        if candidate is None:
            skipped.append({'source_id': message['id'], 'reason': reason})
            continue
        state = decision(candidate, checked)
        rows.append(dict(candidate, decision=state))
        if state == 'create':
            checked.append(candidate['event'])
    return {'version': 1, 'demo': demo, 'calendar_id': calendar_id,
            'created_at': now.isoformat(), 'expires_at': (now+timedelta(hours=1)).isoformat(),
            'rows': rows, 'skipped': skipped, 'coverage': coverage}


def save_plan(path, plan):
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    fd = os.open(str(path), os.O_WRONLY|os.O_CREAT|os.O_TRUNC, 0o600)
    with os.fdopen(fd, 'w') as handle:
        json.dump(plan, handle, ensure_ascii=False, indent=2)
    os.chmod(path, 0o600)


def check_confirmation(plan, confirmed, now):
    if not confirmed or confirmed != digest(plan):
        raise AppError('Для записи нужен код подтверждения именно просмотренного плана.')
    if plan.get('version') != 1 or plan.get('demo'):
        raise AppError('Демо или неизвестный формат нельзя записать в календарь.')
    if not aware(plan['created_at']) <= now < aware(plan['expires_at']):
        raise AppError('План истёк или имеет некорректную дату. Создай новый план.')


def apply_plan(plan, confirmed, calendar, current_mail, now):
    check_confirmation(plan, confirmed, now)
    if calendar.primary() != plan['calendar_id']:
        raise AppError('Аккаунт календаря изменился. Создай новый план.')
    rows = [row for row in plan['rows'] if row['decision'] == 'create']
    if len(rows) > 20:
        raise AppError('Превышен лимит плана.')
    existing = calendar.events(plan['calendar_id'], now)
    eligible, results = [], []
    # All source/preflight checks finish BEFORE the first write.
    for row in rows:
        fresh, reason = parse_invitation(current_mail(row['source_id']), now)
        if fresh is None or fresh != {key: row[key] for key in ['source_id','source_subject','source_fingerprint','event']}:
            raise AppError('Источник изменился или событие уже началось. Создай новый план.')
        state = decision(fresh, existing)
        if state == 'duplicate':
            results.append({'source_id':row['source_id'], 'status':'already_exists'})
        elif state != 'create':
            raise AppError('Календарь изменился: найдено пересечение или возможный перенос. Создай новый план.')
        else:
            eligible.append(row)
            existing.append(row['event'])
    for row in eligible:
        try:
            result = calendar.create_verified(plan['calendar_id'], row['event'])
        except AppError:
            raise AppError('Запись остановлена; ранее подтверждено событий: %d. Результат последней записи может быть неизвестен. Создай новый план перед повтором.' % len([r for r in results if r['status']=='created'])) from None
        results.append(dict(result, source_id=row['source_id'], status='created'))
    return results


def print_plan(plan):
    print('ПРЕДЛОЖЕНИЕ — календарь не изменён. Календарь: ' + plan['calendar_id'])
    labels={'create':'ДОБАВИТЬ', 'duplicate':'УЖЕ ЕСТЬ', 'possible_change':'ВОЗМОЖНЫЙ ПЕРЕНОС — пропущено', 'conflict':'ПЕРЕСЕЧЕНИЕ — пропущено'}
    for row in plan['rows']:
        e=row['event']
        print('\n' + labels[row['decision']] + ': ' + e['summary'])
        for key in ['start','end']:
            print(key + ': ' + aware(e[key]['dateTime']).astimezone(ZoneInfo('Asia/Almaty')).strftime('%Y-%m-%d %H:%M') + ' Алматы')
        if e.get('location'):
            print('Место/условие места из письма: ' + e['location'])
        if row['decision'] == 'create':
            print('Предлагаемое напоминание: за 30 минут.')
        else:
            print('Настройки существующего события не меняются; его напоминания здесь не проверены.')
        print(e['description'])
    print('\nПропущено писем без подходящих данных: ' + str(len(plan['skipped'])))
    for row in plan['skipped']:
        print(row['source_id'] + ': ' + row['reason'])
    print('Проверен только основной календарь; другие календари не проверялись. Конфликты/переносы не меняются автоматически.')
    if plan['coverage'].get('truncated') or plan['coverage'].get('failed_messages'):
        print('ВНИМАНИЕ: выборка писем неполная: ' + json.dumps(plan['coverage'], ensure_ascii=False))
    if not plan['demo'] and any(r['decision']=='create' for r in plan['rows']):
        print('\nЕсли согласен со ВСЕМИ строками ДОБАВИТЬ, выполни:\n.venv-google/bin/python studyradar.py calendar-apply --confirm ' + digest(plan))


def main(command, argv):
    parser=argparse.ArgumentParser(description='Приглашения Gmail → предложение Google Calendar; без модели.')
    parser.add_argument('--days',type=int,default=3)
    parser.add_argument('--limit',type=int,default=10)
    parser.add_argument('--demo',action='store_true')
    parser.add_argument('--confirm')
    args=parser.parse_args(argv)
    private=ROOT/'.private'
    try:
        now=datetime.now(timezone.utc)
        if command=='calendar-apply':
            if args.demo or not args.confirm:
                raise AppError('Сначала просмотри calendar-plan; для записи нужен его --confirm код.')
            plan=json.loads((private/'calendar-plan.json').read_text())
            check_confirmation(plan,args.confirm,now)
            calendar=Calendar(google_token(private,'calendar'))
            gmail=GoogleReader(google_token(private,'gmail'))
            def current(sid):
                mid=resource_id(sid.removeprefix('gmail:'))
                mail=gmail.get('https://gmail.googleapis.com/gmail/v1/users/me/messages/'+mid,{'format':'metadata'})
                headers={h['name'].lower():h.get('value','') for h in mail.get('payload',{}).get('headers',[])}
                return {'id':sid,'subject':headers.get('subject',''),'snippet':mail.get('snippet','')}
            print(json.dumps(apply_plan(plan,args.confirm,calendar,current,now),ensure_ascii=False,indent=2))
            return 0
        if not 1<=args.days<=30 or not 1<=args.limit<=20:
            raise AppError('Допустимо 1–30 дней и 1–20 писем.')
        if args.demo:
            now=datetime(2026,11,23,4,tzinfo=timezone.utc)
            messages=[{'id':'gmail:demoMeeting','subject':'Приглашение: Учебная консультация - вт, 24 нояб 2026 10:15AM - 10:45AM (GMT+5)','snippet':''}]
            plan=make_plan(messages,'DEMO',[],now,{},True)
        else:
            calendar=Calendar(google_token(private,'calendar'))
            cid=calendar.primary()
            mail=GoogleReader(google_token(private,'gmail')).recent_mail(args.days,args.limit)
            plan=make_plan(mail['messages'],cid,calendar.events(cid,now),now,
                           {k:mail[k] for k in ['window_start','window_end','truncated','failed_messages']})
            save_plan(private/'calendar-plan.json',plan)
        print_plan(plan)
        return 0
    except AppError as exc:
        print('Ошибка: '+str(exc));return 1
    except (OSError,ValueError,KeyError,TypeError,AttributeError):
        print('Ошибка плана или локальных данных. Создай calendar-plan заново; секреты скрыты.');return 1
