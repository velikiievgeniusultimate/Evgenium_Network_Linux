#!/usr/bin/env python3
"""Subscription billing, Master Access Switch, 3 tariffs, and clickable calendar engine."""
import calendar
from datetime import date, datetime, timedelta, timezone
import json
import os
from pathlib import Path
import re
import threading
import time

try:
    from zoneinfo import ZoneInfo
    TZ = ZoneInfo('Europe/Moscow')
except Exception:
    TZ = timezone(timedelta(hours=3))

TIMEZONE_NAME = 'Europe/Moscow'
TARIFF_LABELS = {
    'infinite': 'Бесконечный',
    'custom': 'Нестандартный',
    'standard': 'Стандартный',
}
VALID_TARIFFS = frozenset(TARIFF_LABELS)
VALID_DAY_STATES = frozenset({'paid', 'off'})
UNPAID_TEXT = 'Текущий месяц не оплачен'
MAX_CUSTOM_DAYS = 4000
_DATE_RE = re.compile(r'(\d{4})-(\d{2})-(\d{2})\Z')
_MONTH_RE = re.compile(r'(\d{4})-(\d{2})\Z')


class BillingCorruptError(ValueError):
    """Raised when an existing billing.json file cannot be read or parsed cleanly."""


def msk_today() -> date:
    """Return current calendar date in canonical Europe/Moscow timezone."""
    return datetime.now(TZ).date()


def parse_date(value) -> date:
    if not isinstance(value, str):
        raise ValueError('invalid_date')
    m = _DATE_RE.fullmatch(value.strip())
    if not m:
        raise ValueError('invalid_date')
    year, month, day = int(m.group(1)), int(m.group(2)), int(m.group(3))
    if not 2020 <= year <= 2100:
        raise ValueError('invalid_date')
    try:
        return date(year, month, day)
    except ValueError:
        raise ValueError('invalid_date') from None


def parse_month(value=None, today: date | None = None) -> tuple[int, int]:
    ref = today or msk_today()
    if value is None or value == '':
        return ref.year, ref.month
    if not isinstance(value, str):
        raise ValueError('invalid_month')
    m = _MONTH_RE.fullmatch(value.strip())
    if not m:
        raise ValueError('invalid_month')
    year, month = int(m.group(1)), int(m.group(2))
    if not (2020 <= year <= 2100 and 1 <= month <= 12):
        raise ValueError('invalid_month')
    return year, month


def add_one_month(d: date, anchor_day: int | None = None) -> date:
    """Advance one calendar month, clamping to short-month lengths while preserving anchor_day."""
    anchor = int(anchor_day) if anchor_day is not None else d.day
    if not 1 <= anchor <= 31:
        raise ValueError('invalid_date')
    if d.month == 12:
        year, month = d.year + 1, 1
    else:
        year, month = d.year, d.month + 1
    last_day = calendar.monthrange(year, month)[1]
    return date(year, month, min(anchor, last_day))


def default_record() -> dict:
    """Zero-disconnect migration default: infinite tariff, Master Access Switch ON."""
    return {
        'manual_enabled': True,
        'tariff': 'infinite',
        'custom_days': {},
        'standard': None,
        'updated_at': 0,
    }


def _normalize_record(raw) -> dict:
    if not isinstance(raw, dict):
        return default_record()
    tariff = raw.get('tariff', 'infinite')
    if tariff not in VALID_TARIFFS:
        tariff = 'infinite'
    custom_raw = raw.get('custom_days')
    custom_days = {}
    if isinstance(custom_raw, dict):
        for k, v in custom_raw.items():
            if v not in VALID_DAY_STATES:
                continue
            try:
                ds = parse_date(k).isoformat()
            except ValueError:
                continue
            custom_days[ds] = v
    std_raw = raw.get('standard')
    standard = None
    if isinstance(std_raw, dict):
        try:
            pt = parse_date(std_raw.get('paid_through'))
            gs = parse_date(std_raw.get('grace_start'))
            ge = parse_date(std_raw.get('grace_end_excl'))
            anchor = int(std_raw.get('anchor_day', gs.day))
            if 1 <= anchor <= 31:
                standard = {
                    'anchor_day': anchor,
                    'paid_through': pt.isoformat(),
                    'grace_start': gs.isoformat(),
                    'grace_end_excl': ge.isoformat(),
                }
        except (ValueError, TypeError):
            standard = None
    if tariff == 'standard' and standard is None:
        tariff = 'infinite'
    updated_val = raw.get('updated_at')
    if updated_val is None:
        updated_at = 0
    elif isinstance(updated_val, bool):
        raise BillingCorruptError('invalid_updated_at')
    else:
        try:
            updated_at = int(updated_val)
        except (ValueError, TypeError) as exc:
            raise BillingCorruptError('invalid_updated_at') from exc
    rec = {
        'manual_enabled': bool(raw.get('manual_enabled', True)),
        'tariff': tariff,
        'custom_days': custom_days,
        'standard': standard,
        'updated_at': updated_at,
    }
    if isinstance(raw.get('anchor_day'), int) and 1 <= raw['anchor_day'] <= 31:
        rec['anchor_day'] = raw['anchor_day']
    return rec


def load_billing(path) -> dict:
    p = Path(path)
    try:
        text = p.read_text()
    except FileNotFoundError:
        return {'schema': 1, 'accounts': {}}
    except (OSError, UnicodeError) as exc:
        raise BillingCorruptError('corrupt_billing') from exc
    try:
        raw = json.loads(text)
    except (json.JSONDecodeError, ValueError, TypeError) as exc:
        raise BillingCorruptError('corrupt_billing') from exc
    if not isinstance(raw, dict):
        raise BillingCorruptError('corrupt_billing')
    accounts_raw = raw.get('accounts', {})
    if not isinstance(accounts_raw, dict):
        raise BillingCorruptError('corrupt_billing')
    return {
        'schema': 1,
        'accounts': {str(k): _normalize_record(v) for k, v in accounts_raw.items()},
    }


def save_billing(path, doc) -> None:
    p = Path(path)
    p.parent.mkdir(parents=True, mode=0o700, exist_ok=True)
    temporary = p.with_name(f'{p.name}.new.{os.getpid()}.{threading.get_ident()}')
    payload = {
        'schema': 1,
        'accounts': {
            str(k): _normalize_record(v)
            for k, v in (doc.get('accounts') or {}).items()
        },
    }
    fd = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_TRUNC | os.O_NOFOLLOW, 0o600)
    try:
        os.fchmod(fd, 0o600)
        with os.fdopen(fd, 'w') as stream:
            json.dump(payload, stream, separators=(',', ':'))
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, p)
    except BaseException:
        temporary.unlink(missing_ok=True)
        raise
    dfd = os.open(p.parent, os.O_DIRECTORY)
    try:
        os.fsync(dfd)
    finally:
        os.close(dfd)


def get_record(doc: dict, account_id: str) -> dict:
    accounts = doc.get('accounts') if isinstance(doc, dict) else None
    if isinstance(accounts, dict) and account_id in accounts:
        return _normalize_record(accounts[account_id])
    return default_record()


def ensure_record(doc: dict, account_id: str) -> dict:
    if not isinstance(doc, dict):
        raise ValueError('invalid_request')
    accounts = doc.setdefault('accounts', {})
    if account_id not in accounts:
        accounts[account_id] = default_record()
    else:
        accounts[account_id] = _normalize_record(accounts[account_id])
    return accounts[account_id]


def _prune_custom_days(custom_days: dict, ref_today: date) -> None:
    if len(custom_days) <= MAX_CUSTOM_DAYS:
        return
    cutoff = (ref_today - timedelta(days=180)).isoformat()
    for ds in [k for k, v in list(custom_days.items()) if v == 'off' and k < cutoff]:
        custom_days.pop(ds, None)
    if len(custom_days) > MAX_CUSTOM_DAYS:
        for ds in sorted(k for k, v in custom_days.items() if v == 'off'):
            custom_days.pop(ds, None)
            if len(custom_days) <= MAX_CUSTOM_DAYS:
                break
    if len(custom_days) > MAX_CUSTOM_DAYS:
        for ds in sorted(custom_days):
            custom_days.pop(ds, None)
            if len(custom_days) <= MAX_CUSTOM_DAYS:
                break


def _mark_range(custom_days: dict, start: date, end_incl: date, state: str = 'paid') -> None:
    d = start
    while d <= end_incl:
        custom_days[d.isoformat()] = state
        d += timedelta(days=1)


def _contiguous_paid_end(custom_days: dict, start: date) -> date | None:
    cur = start
    last = None
    while custom_days.get(cur.isoformat()) == 'paid':
        last = cur
        cur += timedelta(days=1)
    return last


def _standard_day_state(d: date, custom_days: dict, std_pt: date, std_gs: date, std_ge: date) -> str:
    explicit = custom_days.get(d.isoformat())
    if explicit == 'paid':
        return 'paid'
    if explicit == 'off':
        return 'off'
    if std_gs <= d < std_ge:
        return 'grace'
    if d <= std_pt:
        return 'paid'
    return 'off'


def _standard_contiguous_paid_end(start: date, custom_days: dict, std_pt: date, std_gs: date, std_ge: date) -> date | None:
    cur = start
    last = None
    while _standard_day_state(cur, custom_days, std_pt, std_gs, std_ge) == 'paid':
        last = cur
        cur += timedelta(days=1)
    return last


def set_manual_access(doc: dict, account_id: str, enabled: bool, today: date | None = None, month: str | None = None) -> dict:
    if not isinstance(enabled, bool):
        raise ValueError('invalid_request')
    rec = ensure_record(doc, account_id)
    rec['manual_enabled'] = enabled
    rec['updated_at'] = int(time.time())
    return evaluate_account(doc, account_id, today=today, month=month)


def set_tariff(doc: dict, account_id: str, tariff: str, today: date | None = None, month: str | None = None) -> dict:
    if not isinstance(tariff, str) or tariff not in VALID_TARIFFS:
        raise ValueError('invalid_tariff')
    rec = ensure_record(doc, account_id)
    if tariff == 'standard' and rec.get('standard') is None:
        return start_standard(doc, account_id, today=today, month=month)
    rec['tariff'] = tariff
    rec['updated_at'] = int(time.time())
    return evaluate_account(doc, account_id, today=today, month=month)


def start_standard(doc: dict, account_id: str, today: date | None = None, month: str | None = None) -> dict:
    ref = today or msk_today()
    rec = ensure_record(doc, account_id)
    custom_days = rec['custom_days']
    paid_end = _contiguous_paid_end(custom_days, ref)
    if paid_end is not None:
        paid_through = paid_end
        grace_start = paid_through + timedelta(days=1)
        anchor_day = grace_start.day
        grace_end_excl = add_one_month(grace_start, anchor_day)
    else:
        anchor_day = ref.day
        grace_start = add_one_month(ref, anchor_day)
        paid_through = grace_start - timedelta(days=1)
        _mark_range(custom_days, ref, paid_through, 'paid')
        grace_end_excl = add_one_month(grace_start, anchor_day)
    rec['tariff'] = 'standard'
    rec['standard'] = {
        'anchor_day': anchor_day,
        'paid_through': paid_through.isoformat(),
        'grace_start': grace_start.isoformat(),
        'grace_end_excl': grace_end_excl.isoformat(),
    }
    _prune_custom_days(custom_days, ref)
    rec['updated_at'] = int(time.time())
    return evaluate_account(doc, account_id, today=ref, month=month)


def mark_paid(doc: dict, account_id: str, today: date | None = None, month: str | None = None) -> dict:
    ref = today or msk_today()
    rec = ensure_record(doc, account_id)
    if rec['tariff'] != 'standard' or not isinstance(rec.get('standard'), dict):
        raise ValueError('billing_not_standard')
    std = rec['standard']
    anchor_day = int(std['anchor_day'])
    grace_start = parse_date(std['grace_start'])
    grace_end_excl = parse_date(std['grace_end_excl'])
    custom_days = rec['custom_days']
    _mark_range(custom_days, grace_start, grace_end_excl - timedelta(days=1), 'paid')
    if ref < grace_end_excl:
        new_paid_through = grace_end_excl - timedelta(days=1)
        new_grace_start = grace_end_excl
        new_grace_end_excl = add_one_month(new_grace_start, anchor_day)
        new_anchor = anchor_day
    else:
        new_anchor = ref.day
        new_grace_start = add_one_month(ref, new_anchor)
        new_paid_through = new_grace_start - timedelta(days=1)
        _mark_range(custom_days, ref, new_paid_through, 'paid')
        new_grace_end_excl = add_one_month(new_grace_start, new_anchor)
    rec['standard'] = {
        'anchor_day': new_anchor,
        'paid_through': new_paid_through.isoformat(),
        'grace_start': new_grace_start.isoformat(),
        'grace_end_excl': new_grace_end_excl.isoformat(),
    }
    for ds in [k for k, v in list(custom_days.items()) if v == 'off' and ref.isoformat() <= k <= new_paid_through.isoformat()]:
        custom_days.pop(ds, None)
    _prune_custom_days(custom_days, ref)
    rec['updated_at'] = int(time.time())
    return evaluate_account(doc, account_id, today=ref, month=month)


def toggle_day(doc: dict, account_id: str, date_str: str, state: str | None = None, today: date | None = None, month: str | None = None) -> dict:
    ref = today or msk_today()
    d = parse_date(date_str)
    rec = ensure_record(doc, account_id)
    ds = d.isoformat()
    if state is None:
        current = rec['custom_days'].get(ds)
        if current == 'paid':
            new_state = 'off'
        elif current == 'off':
            new_state = 'paid'
        else:
            if rec['tariff'] == 'standard' and isinstance(rec.get('standard'), dict):
                pt = parse_date(rec['standard']['paid_through'])
                new_state = 'off' if d <= pt else 'paid'
            else:
                new_state = 'paid'
    elif isinstance(state, str) and state in VALID_DAY_STATES:
        new_state = state
    else:
        raise ValueError('invalid_request')

    rec['custom_days'][ds] = new_state
    if rec['tariff'] == 'standard' and isinstance(rec.get('standard'), dict):
        std = rec['standard']
        pt = parse_date(std['paid_through'])
        anchor = int(std.get('anchor_day') or parse_date(std['grace_start']).day)
        if new_state == 'paid' and d == pt + timedelta(days=1):
            new_pt = _contiguous_paid_end(rec['custom_days'], d) or d
            gs = new_pt + timedelta(days=1)
            ge = add_one_month(gs, anchor)
            rec['standard'] = {
                'anchor_day': anchor,
                'paid_through': new_pt.isoformat(),
                'grace_start': gs.isoformat(),
                'grace_end_excl': ge.isoformat(),
            }
        elif new_state == 'off' and d == pt and d >= ref:
            new_pt = d - timedelta(days=1)
            gs = new_pt + timedelta(days=1)
            ge = add_one_month(gs, anchor)
            rec['standard'] = {
                'anchor_day': anchor,
                'paid_through': new_pt.isoformat(),
                'grace_start': gs.isoformat(),
                'grace_end_excl': ge.isoformat(),
            }
    else:
        rec.pop('anchor_day', None)
    _prune_custom_days(rec['custom_days'], ref)
    rec['updated_at'] = int(time.time())
    return evaluate_account(doc, account_id, today=ref, month=month)


def add_days(doc: dict, account_id: str, days: int = 1, today: date | None = None, month: str | None = None) -> dict:
    if type(days) is not int or not 1 <= days <= 366:
        raise ValueError('invalid_days')
    ref = today or msk_today()
    rec = ensure_record(doc, account_id)
    custom_days = rec['custom_days']
    if rec['tariff'] == 'standard' and isinstance(rec.get('standard'), dict):
        std = rec['standard']
        pt = parse_date(std['paid_through'])
        anchor = int(std.get('anchor_day') or parse_date(std['grace_start']).day)
        start = max(ref, pt + timedelta(days=1))
        new_pt = start + timedelta(days=days - 1)
        _mark_range(custom_days, start, new_pt, 'paid')
        gs = new_pt + timedelta(days=1)
        ge = add_one_month(gs, anchor)
        rec['standard'] = {
            'anchor_day': anchor,
            'paid_through': new_pt.isoformat(),
            'grace_start': gs.isoformat(),
            'grace_end_excl': ge.isoformat(),
        }
    else:
        paid_end = _contiguous_paid_end(custom_days, ref)
        start = (paid_end + timedelta(days=1)) if paid_end is not None else ref
        _mark_range(custom_days, start, start + timedelta(days=days - 1), 'paid')
        rec.pop('anchor_day', None)
    _prune_custom_days(custom_days, ref)
    rec['updated_at'] = int(time.time())
    return evaluate_account(doc, account_id, today=ref, month=month)


def add_month(doc: dict, account_id: str, today: date | None = None, month: str | None = None) -> dict:
    ref = today or msk_today()
    rec = ensure_record(doc, account_id)
    custom_days = rec['custom_days']
    if rec['tariff'] == 'standard' and isinstance(rec.get('standard'), dict):
        std = rec['standard']
        pt = parse_date(std['paid_through'])
        if pt >= ref:
            start = pt + timedelta(days=1)
            anchor = int(std.get('anchor_day') or start.day)
        else:
            start = ref
            anchor = start.day
        end_excl = add_one_month(start, anchor)
        new_pt = end_excl - timedelta(days=1)
        _mark_range(custom_days, start, new_pt, 'paid')
        for ds in [k for k, v in list(custom_days.items()) if v == 'off' and ref.isoformat() <= k <= new_pt.isoformat()]:
            custom_days.pop(ds, None)
        gs = end_excl
        ge = add_one_month(gs, anchor)
        rec['standard'] = {
            'anchor_day': anchor,
            'paid_through': new_pt.isoformat(),
            'grace_start': gs.isoformat(),
            'grace_end_excl': ge.isoformat(),
        }
    else:
        paid_end = _contiguous_paid_end(custom_days, ref)
        if paid_end is not None:
            start = paid_end + timedelta(days=1)
            last_start_day = calendar.monthrange(start.year, start.month)[1]
            anchor_cand = rec.get('anchor_day')
            if type(anchor_cand) is int and 1 <= anchor_cand <= 31 and (start.day == anchor_cand or (start.day == last_start_day and anchor_cand > start.day)):
                anchor = anchor_cand
            else:
                anchor = start.day
                rec['anchor_day'] = anchor
        else:
            start = ref
            anchor = start.day
            rec['anchor_day'] = anchor
        end_excl = add_one_month(start, anchor)
        _mark_range(custom_days, start, end_excl - timedelta(days=1), 'paid')
    _prune_custom_days(custom_days, ref)
    rec['updated_at'] = int(time.time())
    return evaluate_account(doc, account_id, today=ref, month=month)


def evaluate_account(doc: dict, account_id: str, today: date | None = None, month: str | None = None) -> dict:
    ref = today or msk_today()
    cal_year, cal_month = parse_month(month, today=ref)
    rec = get_record(doc, account_id)
    tariff = rec['tariff']
    manual_enabled = bool(rec['manual_enabled'])
    custom_days = rec['custom_days']
    std = rec.get('standard')

    in_grace = False
    unpaid_notice = False
    paid_until = None
    grace_until = None
    next_payment_date = None
    remaining_days = None

    std_pt = parse_date(std['paid_through']) if std else None
    std_gs = parse_date(std['grace_start']) if std else None
    std_ge = parse_date(std['grace_end_excl']) if std else None

    if tariff == 'infinite':
        tariff_allowed = True
        status = 'active_infinite'
        remaining_days = None
        paid_end = _contiguous_paid_end(custom_days, ref)
        if paid_end is not None:
            paid_until = paid_end.isoformat()
    elif tariff == 'custom':
        paid_end = _contiguous_paid_end(custom_days, ref)
        tariff_allowed = paid_end is not None
        status = 'active_custom' if tariff_allowed else 'suspended_calendar'
        if paid_end is not None:
            paid_until = paid_end.isoformat()
            remaining_days = (paid_end - ref).days + 1
        else:
            paid_until = None
            remaining_days = 0
    else:
        # standard
        grace_until = (std_ge - timedelta(days=1)).isoformat()
        next_payment_date = std_gs.isoformat()
        today_str = ref.isoformat()
        today_state = _standard_day_state(ref, custom_days, std_pt, std_gs, std_ge)
        if today_state == 'paid':
            paid_end = _standard_contiguous_paid_end(ref, custom_days, std_pt, std_gs, std_ge)
            tariff_allowed = True
            status = 'active_paid'
            remaining_days = (paid_end - ref).days + 1
            paid_until = paid_end.isoformat()
        elif today_state == 'grace':
            tariff_allowed = True
            status = 'grace_unpaid'
            in_grace = True
            unpaid_notice = True
            remaining_days = 0
            paid_until = std_pt.isoformat()
        elif custom_days.get(today_str) == 'off':
            tariff_allowed = False
            status = 'suspended_calendar'
            in_grace = False
            unpaid_notice = ref >= std_gs
            remaining_days = 0
            paid_until = None
        else:
            tariff_allowed = False
            status = 'suspended_unpaid'
            in_grace = False
            unpaid_notice = True
            remaining_days = 0
            paid_until = std_pt.isoformat()

    if not manual_enabled:
        vpn_allowed = False
        status = 'disabled_by_admin'
        in_grace = False
    else:
        vpn_allowed = tariff_allowed

    num_days = calendar.monthrange(cal_year, cal_month)[1]
    cal_days = []
    for day_num in range(1, num_days + 1):
        d = date(cal_year, cal_month, day_num)
        ds = d.isoformat()
        explicit = custom_days.get(ds)
        if explicit == 'paid':
            d_state = 'paid'
        elif explicit == 'off':
            d_state = 'off'
        elif tariff == 'standard' and std_pt is not None:
            if std_gs <= d < std_ge:
                d_state = 'grace'
            elif d <= std_pt:
                d_state = 'paid'
            else:
                d_state = 'off'
        elif tariff == 'infinite':
            d_state = 'infinite'
        else:
            d_state = 'off'
        cal_days.append({'date': ds, 'state': d_state})

    return {
        'schema': 1,
        'timezone': TIMEZONE_NAME,
        'today': ref.isoformat(),
        'tariff': tariff,
        'tariff_label': TARIFF_LABELS[tariff],
        'access_enabled': manual_enabled,
        'vpn_allowed': vpn_allowed,
        'status': status,
        'in_grace': in_grace,
        'unpaid_notice': unpaid_notice,
        'unpaid_text': UNPAID_TEXT if unpaid_notice else '',
        'remaining_days': remaining_days,
        'paid_until': paid_until,
        'grace_until': grace_until,
        'next_payment_date': next_payment_date,
        'calendar': {
            'year': cal_year,
            'month': cal_month,
            'days': cal_days,
        },
    }
