"""Jalali (Shamsi) calendar helpers used across the app.

Dates are stored as zero padded strings: "YYYY-MM-DD" in the Jalali calendar.
"""

import datetime
import re

PERSIAN_MONTHS = [
    "فروردین", "اردیبهشت", "خرداد", "تیر", "مرداد", "شهریور",
    "مهر", "آبان", "آذر", "دی", "بهمن", "اسفند",
]

# Saturday is the first day of the week in Iran.
PERSIAN_WEEKDAYS = [
    "شنبه", "یکشنبه", "دوشنبه", "سه‌شنبه", "چهارشنبه", "پنجشنبه", "جمعه",
]

_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def gregorian_to_jalali(gy, gm, gd):
    g_d_m = [0, 31, 59, 90, 120, 151, 181, 212, 243, 273, 304, 334]
    gy2 = gy - 1600
    gm2 = gm - 1
    gd2 = gd - 1
    g_day_no = 365 * gy2 + (gy2 + 3) // 4 - (gy2 + 99) // 100 + (gy2 + 399) // 400
    g_day_no += g_d_m[gm2] + gd2
    if gm2 > 1 and ((gy % 4 == 0 and gy % 100 != 0) or gy % 400 == 0):
        g_day_no += 1
    j_day_no = g_day_no - 79
    j_np = j_day_no // 12053
    j_day_no %= 12053
    jy = 979 + 33 * j_np + 4 * (j_day_no // 1461)
    j_day_no %= 1461
    if j_day_no >= 366:
        jy += (j_day_no - 1) // 365
        j_day_no = (j_day_no - 1) % 365
    if j_day_no < 186:
        jm = 1 + j_day_no // 31
        jd = 1 + j_day_no % 31
    else:
        jm = 7 + (j_day_no - 186) // 30
        jd = 1 + (j_day_no - 186) % 30
    return jy, jm, jd


def jalali_to_gregorian(jy, jm, jd):
    jy += 1595
    days = -355668 + (365 * jy) + ((jy // 33) * 8) + (((jy % 33) + 3) // 4) + jd
    if jm < 7:
        days += (jm - 1) * 31
    else:
        days += ((jm - 1) * 30) + 6
    gy = 400 * (days // 146097)
    days %= 146097
    if days > 36524:
        days -= 1
        gy += 100 * (days // 36524)
        days %= 36524
        if days >= 365:
            days += 1
    gy += 4 * (days // 1461)
    days %= 1461
    if days > 365:
        gy += (days - 1) // 365
        days = (days - 1) % 365
    gd = days + 1
    leap = (gy % 4 == 0 and gy % 100 != 0) or (gy % 400 == 0)
    month_days = [0, 31, 29 if leap else 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]
    gm = 0
    while gm < 13 and gd > month_days[gm]:
        gd -= month_days[gm]
        gm += 1
    return gy, gm, gd


def today_jalali():
    g = datetime.date.today()
    return gregorian_to_jalali(g.year, g.month, g.day)


def today_str():
    jy, jm, jd = today_jalali()
    return f"{jy:04d}-{jm:02d}-{jd:02d}"


def jalali_to_date(jy, jm, jd):
    return datetime.date(*jalali_to_gregorian(jy, jm, jd))


def date_to_jalali(d):
    return gregorian_to_jalali(d.year, d.month, d.day)


def parse(jdate):
    if not isinstance(jdate, str) or not _DATE_RE.match(jdate):
        raise ValueError(f"invalid jalali date: {jdate!r}")
    jy, jm, jd = (int(part) for part in jdate.split("-"))
    if not valid(jy, jm, jd):
        raise ValueError(f"invalid jalali date: {jdate!r}")
    return jy, jm, jd


def is_leap(jy):
    g = datetime.date(*jalali_to_gregorian(jy, 12, 30))
    return gregorian_to_jalali(g.year, g.month, g.day) == (jy, 12, 30)


def month_len(jy, jm):
    if not 1 <= jm <= 12:
        raise ValueError("month out of range")
    if jm <= 6:
        return 31
    if jm <= 11:
        return 30
    return 30 if is_leap(jy) else 29


def valid(jy, jm, jd):
    if not (1 <= jm <= 12):
        return False
    if not (1 <= jd <= month_len(jy, jm)):
        return False
    return 1 <= jy <= 9999


def valid_str(jdate):
    try:
        parse(jdate)
        return True
    except Exception:
        return False


def add_days(jdate, days):
    jy, jm, jd = parse(jdate)
    g = jalali_to_date(jy, jm, jd) + datetime.timedelta(days=int(days))
    ny, nm, nd = date_to_jalali(g)
    return f"{ny:04d}-{nm:02d}-{nd:02d}"


def weekday_index(jdate):
    jy, jm, jd = parse(jdate)
    d = jalali_to_date(jy, jm, jd)
    return (d.weekday() + 2) % 7


def weekday_name(jdate):
    return PERSIAN_WEEKDAYS[weekday_index(jdate)]


def month_name(jm):
    return PERSIAN_MONTHS[int(jm) - 1]


def format_short(jdate, with_weekday=True):
    jy, jm, jd = parse(jdate)
    base = f"{jd} {PERSIAN_MONTHS[jm - 1]}"
    if with_weekday:
        return f"{weekday_name(jdate)} {base}"
    return base


def format_full(jdate):
    jy, jm, jd = parse(jdate)
    return f"{weekday_name(jdate)} {jd} {PERSIAN_MONTHS[jm - 1]} {jy}"
